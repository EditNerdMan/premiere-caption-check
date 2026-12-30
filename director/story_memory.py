"""Short-range transcript memory and local, opt-in editorial feedback."""

import itertools
import json
import re
import statistics
from collections import Counter
from pathlib import Path

SENSITIVE = re.compile(
    r"추모|사고|피해|부상|학대|장례|폭력|사망|유족|고통|응급|사과문|죽음"
)
STOP = {
    "그것",
    "이것",
    "저것",
    "이거",
    "저거",
    "그거",
    "그때",
    "사람",
    "저희",
    "우리",
    "여기",
    "경우",
    "지금",
    "사실",
    "그냥",
    "생각",
    "이런",
    "하는",
    "다른",
    "이렇게",
    "그렇게",
    "그런",
    "아니",
    "그게",
    "제가",
    "제일",
    "자체",
    "하나",
    "있는",
    "자신",
    "때문",
    "말씀",
    "어떤",
    "얘기",
    "정도",
    "정말",
    "약간",
    "거기",
    "같은",
    "근데",
    "진짜",
    "그래서",
}


def topic(group):
    terms = []
    for _, _, token, p in group:
        if p < 0.78:
            continue
        match = re.fullmatch(
            r"([가-힣]{2,6}?)(?:으로는|에서는|보다|까지|에서|라는|으로|마다|은|는|이|가|을|를|의|에|도|랑)[?.!,]?",
            token.strip(),
        )
        if not match:
            continue
        noun = match[1]
        if noun in STOP or re.search(
            "었|았|했|없|있|인데|어떻|그렇|이렇|[하다되겠졌했렸쳤라싶]$", noun
        ):
            continue
        terms.append(noun)
    if not terms:
        return ""
    counts = Counter(terms)
    return max(terms, key=lambda n: (counts[n], len(n), terms.index(n)))


def remember(words, cuts, duration):
    result = []
    setup = None
    used = set()
    for i, (a, b, text, p) in enumerate(words):
        if i and a - words[i - 1][1] > 4.5:
            setup = None
        if setup and a - setup[0] > 45:
            setup = None
        if SENSITIVE.search(text):
            setup = None
            continue
        if p < 0.66:
            continue
        nearby = [w for w in words[max(0, i - 12) : i + 1] if a - w[1] < 5]
        before = " ".join(w[2].strip() for w in nearby)
        following = [w for w in words[i : i + 5] if w[0] < a + 1.4 and w[3] >= 0.65]
        after = " ".join(w[2].strip() for w in following)
        if SENSITIVE.search(before + " " + after):
            setup = None
            continue
        question = text.strip().endswith("?")
        expect = re.search(
            "당연히|분명히|틀림없이|예상했|줄 알았|처음엔|처음에는|알고 있었", text
        )
        chain = [w for w in nearby if w[2].endswith("?") and w[3] >= 0.65]
        twist = None
        if re.search("의외|뜻밖|상상도 못|예상 밖|놀랐", after) and not re.search(
            "안 놀|아닌|않|아니", after
        ):
            repeated = [
                w
                for w in nearby
                if w[3] >= 0.8 and re.fullmatch(r"[가-힣]{2,6}[.?!]?", w[2].strip())
            ]
            for _, _, word, _ in reversed(repeated):
                name = word.strip(" .?!")
                earlier = [w for w in repeated if w[2].strip(" .?!") == name]
                if (
                    name not in STOP
                    and len(earlier) >= 2
                    and any(w[2].endswith("?") for w in earlier)
                ):
                    twist = ("echo", f"다시 묻게 된 한마디, ‘{name}’", earlier[0][0])
                    break
        if not twist and re.search("아니라|반대로|뒤집|바뀌", text):
            candidates = [w for w in words[max(0, i - 48) : i] if a - w[1] < 20]
            setup_words = " ".join(w[2].strip() for w in candidates)
            if (
                candidates
                and not SENSITIVE.search(setup_words)
                and re.search("당연|생각했|예상|줄 알았", setup_words)
                and not any(
                    y[0] - x[1] > 4.5 for x, y in itertools.pairwise(candidates)
                )
            ):
                twist = ("reversal", "처음 예상과는 정반대", candidates[0][0])
        if question and len(chain) >= 3 and chain[-1][0] - chain[0][0] > 1.5:
            context = " ".join(
                w[2].strip()
                for w in words[max(0, i - 24) : i + 1]
                if a - w[1] < 10 and w[3] >= 0.65
            )
            label = "대답할 틈도 없이 또 질문"
            if (
                "이름" in context
                and "강아지" in context
                and re.search(r"([가-힣]{2,4})이라는 강아지.{0,15}\1", context)
            ):
                label = "이름 한 번에 귀가 쫑긋"
            twist = ("questions", label, chain[0][0])
        if text.strip() in ("아니라", "아니고", "아닌데", "아니었어요"):
            tail = [
                w[2].strip()
                for w in words[i + 1 : i + 5]
                if w[0] - b < 2.7 and w[3] >= 0.78
            ]
            finding = re.match(
                r"([가-힣]{1,5}기)가? (어렵|어려|힘들|쉽지)", " ".join(tail)
            )
            if finding:
                twist = ("contrast", f"진짜 난관은 {finding[1]}", nearby[0][0])
            elif len(nearby) > 2 and any(
                w[2].strip() in ("때문이", "때문은", "문제가", "이유가")
                for w in nearby[:-1]
            ):
                twist = ("contrast", "이유는 따로 있었다", nearby[0][0])
        if twist and twist[1] not in used:
            kind, line, origin = twist
            start = (
                next(
                    (
                        c
                        for c in cuts
                        if a < c < a + 1.2
                        and kind == "contrast"
                        and c < words[i + 1][1]
                    ),
                    a,
                )
                if i + 1 < len(words)
                else a
            )
            end = min(
                start + 2.35, next((c for c in cuts if c > start), duration), duration
            )
            if end - start >= max(1.3, len(line) / 10) and not SENSITIVE.search(
                " ".join(w[2] for w in words[i : i + 5])
            ):
                result.append(
                    {
                        "cue": [start, end, "turn", line, ""],
                        "signal": kind,
                        "source": before
                        + " … "
                        + " ".join(w[2].strip() for w in words[i + 1 : i + 5]),
                        "setup": origin,
                        "reviewOnly": True,
                    }
                )
                used.add(line)
                setup = None
                continue
        if question or expect:
            focus = topic(nearby)
            setup = (a, focus, before, question, i) if focus else None
            continue
        if not setup or a - setup[0] < 0.28:
            continue
        t, focus, source, asked, index = setup
        immediate = a - t < 3.5 and i - index <= 4
        if not immediate and focus not in before + " " + after:
            continue
        if re.search("아닐 수도|아니지만|아닌가|모르겠|아마|글쎄|같아요", after):
            continue
        signal = None
        if (
            asked
            and immediate
            and re.fullmatch("아니요|아닙니다|아니에요", text.strip(" .!,"))
        ):
            line = f"{focus}, 돌아온 답은 ‘아니요’"
            signal = "denial"
        elif (
            not asked
            and re.search("반대로|반전|그런데|하지만|오히려|알고 보니", after)
            and re.search("아니|반대|달랐|없었|못했|실패|뜻밖", after)
        ):
            line = f"{focus}, 예상을 뒤집다"
            signal = "reversal"
        elif (
            asked
            and not immediate
            and re.search("결론은|정답은|결과는|알고 보니", after)
        ):
            line = f"다시 돌아온 {focus} 이야기"
            signal = "return"
        if not signal:
            continue
        setup = None
        start = float(a)
        end = min(start + 2.5, next((c for c in cuts if c > start), duration), duration)
        if line in used or end - start < max(1.5, len(line) / 10):
            continue
        used.add(line)
        result.append(
            {
                "cue": [start, end, "turn", line, ""],
                "signal": signal,
                "source": source + " … " + after,
                "setup": float(t),
                "reviewOnly": True,
            }
        )
    return result


def learn(folder, destination, parent=None):
    import operator_review as op
    import show_pass

    folder = Path(folder)
    plan = json.loads((folder / "plan.json").read_text())
    rows = json.loads((folder / "votes.json").read_text())
    reviewed = op.review(plan, rows)["operator"]["reviewed"]
    if not reviewed:
        raise ValueError("저장된 채택 또는 기각이 없습니다")
    source = Path(json.loads((folder / "local.json").read_text())["source"])
    key = op.fingerprint(source)
    if key != plan["digest"]:
        raise ValueError("Source changed")
    style = plan["design"]
    if parent:
        if not Path(parent).is_file():
            raise ValueError("Missing profile")
        style = show_pass.theme(Path(parent), [])
        if style["design"] != plan["design"]["design"]:
            raise ValueError("다른 디자인 설정입니다")
    lock = update(style, key, plan["notes"], rows)
    with Path(destination).open("x") as f:
        json.dump(lock, f)


def update(style, key, notes, rows):
    profile = {
        k: style[k]
        for k in (
            "design",
            "name",
            "votes",
            "paired",
            "archive",
            "habits",
            "treatment",
            "scenes",
        )
        if k in style
    }
    sessions = dict(style.get("sessions", {}))
    counts = {}
    lengths = []
    for note, row in zip(notes, rows, strict=True):
        if row["state"] == "pending":
            continue
        stats = counts.setdefault(note["signal"], [0, 0, 0])
        stats[("accept", "edit", "reject").index(row["state"])] += 1
        if row["state"] != "reject":
            lengths.append(len(row["text"].strip()))
    if not counts:
        raise ValueError("No decisions")
    sessions[key] = {"counts": counts, "lengths": lengths}
    profile["sessions"] = sessions
    return profile


def personalize(notes, words, cuts, duration, style, digest):
    stats = {}
    lengths = []
    for key, session in style.get("sessions", {}).items():
        if key == digest:
            continue
        lengths.extend(session["lengths"])
        for signal, (accept, edit, reject) in session["counts"].items():
            yes, no = stats.get(signal, (0, 0))
            stats[signal] = (yes + accept + edit, no + reject)
    target = statistics.median(lengths) if len(lengths) >= 4 else None
    memory = remember(words, cuts, duration)

    def priority(note):
        yes, no = stats.get(note["signal"], (0, 0))
        score = (yes - no) / (yes + no + 3)
        if target:
            score -= min(0.4, abs(len(note["cue"][3]) - target) / 30)
        return score + (0.45 if "setup" in note else 0)

    kept = []
    held = []
    for n in sorted(memory + notes, key=priority, reverse=True):
        if n["signal"] == "topic":
            raw = n["source"]
            head = re.split(
                "[, ]", n["cue"][3].removeprefix("쉽지 않은 ").removeprefix("왜 ")
            )[0]
            if (
                ("직접 해보니" in n["cue"][3] and "직접" not in raw)
                or head in ("종류", "경우", "정도", "상황", "저희", "사람")
                or ("에 따라" in n["cue"][3] and head + " 따라" not in raw)
            ):
                held.append(dict(n, reason="weak-anchor"))
                continue
        yes, no = stats.get(n["signal"], (0, 0))
        if no >= 4 and no >= 3 * max(yes, 1):
            held.append(dict(n, reason="operator-history"))
            continue
        if any(
            abs(n["cue"][0] - r["cue"][0]) < 4 or n["cue"][3] == r["cue"][3]
            for r in kept
        ):
            held.append(dict(n, reason="spacing"))
            continue
        kept.append(n)
    return sorted(kept, key=lambda r: r["cue"][0]), held

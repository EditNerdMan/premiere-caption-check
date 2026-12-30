"""Local editorial decisions with reasons and a per-series design lock."""

import json
import re
from pathlib import Path

import numpy as np


def audition(words, cuts, energy, seconds, protected=(), mixed=False):
    """Run the existing proposer unchanged and classify each suggestion."""
    import edit_pass

    candidates = edit_pass.propose(words, cuts, energy, seconds)
    result = []
    x = np.asarray(energy)
    for c in candidates:
        t = c["at"]
        i = round(t * 50)
        near = [w for w in words if w[1] > t - 1.8 and w[0] < t + 1.0]
        text = " ".join(w[2].strip() for w in near)
        reasons = []
        if mixed:
            reasons.append("existing-mix")
        if not words:
            reasons.append("missing-transcript")
        if any(a < t + 0.32 and b > t - 0.08 for a, b in protected):
            reasons.append("protected")
        if any(w[0] < t + 0.36 and w[1] > t - 0.045 for w in near):
            reasons.append("speech-edge")
        if re.search(
            r"하하|호호|흐흐|웃음|박수|한숨|울음|탄식|흑흑|죄송|추모|사망|사고|부상|피해|고통",
            text,
        ):
            reasons.append("preserve-reaction-or-sensitive")
        if any(w[3] < 0.28 and w[0] < t + 0.55 and w[1] > t - 0.42 for w in near):
            reasons.append("uncertain-speech")
        window = x[i - 3 : i + 14]
        # Guard existing attacks and sustained foreground sound.
        if len(window) and (
            np.percentile(window, 70) > -4.7
            or np.percentile(window, 90) - np.median(x[i - 12 : i]) > 3.3
        ):
            reasons.append("foreground")
        reason = c.get("reason")
        if reason == "speech":
            reasons.append("plain-ending")
        if reason == "cut" and not re.search(
            r"[?!]|반전|그런데|설마|진짜|갑자기|드디어", text
        ):
            reasons.append("unmarked-cut")
        if reason == "question":
            gap = min((w[0] - t for w in words if w[0] > t), default=float("inf"))
            if gap > 2.5 or (len(window) and np.mean(window) < -10):
                reasons.append("preserve-pause")
        if t < 0.5 or seconds - t < 0.9:
            reasons.append("edge")
        if any(r["play"] and t - r["at"] < 6.0 for r in result):
            reasons.append("spacing")
        result.append(dict(c, play=not reasons, hold=reasons))
    return result


THEMES = {
    "debate": ("#241A41", "#FFD372", "#87F1DF", 0.77),
    "sports": ("#0B2037", "#AEF34A", "#78DBFF", 0.80),
    "culture": ("#122C2A", "#FFE6BA", "#FFB182", 0.83),
    "neutral": ("#172333", "#FCF8EE", "#C0E5FF", 0.81),
}


def choose(words):
    text = " ".join(w[2].strip() for w in words if w[3] >= 0.42)
    rules = {
        "sports": r"선수|근력|체력|순발력|경기|맞대결|감독|득점|달리기",
        "culture": r"전시|박물관|문화|작품|공예|미술|전통|장인",
        "debate": r"찬성|반대|주장|논쟁|공감|반박|취향|파로서|의견|과연|아니에요\?",
    }
    votes = {key: len(set(re.findall(rx, text))) for key, rx in rules.items()}
    best = max(votes.values())
    return (
        max(votes, key=votes.get)
        if best >= 2 and list(votes.values()).count(best) == 1
        else "neutral"
    ), votes


def theme(series, words):
    name, votes = choose(words)
    if not series.exists():
        series.parent.mkdir(exist_ok=True, parents=True)
        with series.open("x", encoding="utf8") as f:
            json.dump({"name": name, "design": THEMES[name], "votes": votes}, f)
    saved = json.loads(series.read_text())
    if saved["name"] not in THEMES or list(THEMES[saved["name"]]) != saved["design"]:
        raise ValueError("Check design lock")
    return saved


def reactions(words, motion, cuts, duration, contextual=True):
    proposals = []
    previous = -10
    for j, r in enumerate(motion):
        t = r["t"]
        if j < 1 or t < previous + 3 or t > duration - 1.45:
            continue
        before = motion[j - 1]
        if t - before["t"] > 0.31 or any(before["t"] < c <= t for c in cuts):
            continue
        around = [
            w for w in words if t - 2.7 < w[1] and w[0] < t + 1.7 and w[3] >= 0.45
        ]
        if not around:
            continue
        evidence = " ".join(w[2].strip() for w in around)
        if re.search("부상|추모|피해|울음|고통|사망|응급|사고", evidence):
            continue

        def raised(z):
            return sum(h[2] > 0.025 for h in z["hands"])

        def smile(p):
            return abs(p[7]) < 1 and p[4] > 0.306 and p[6] > 0.006 and p[5] < 0.14

        def matched(a, b):
            return any(
                smile(p)
                and smile(q)
                and abs(p[0] - q[0]) < 0.09
                and abs(p[1] - q[1]) < 0.08
                for p in a["people"]
                for q in b["people"]
            )

        tag = ""
        if min(raised(r), raised(before)):
            two = (
                raised(r) >= 2
                and j + 1 < len(motion)
                and raised(motion[j + 1]) >= 2
                and len(r["people"]) == 1
            )
            tag = "hands"
            caption = "두 손까지 동원한 설명" if two else "말에 힘을 싣는 손짓"
            if re.search("과학|조합|미쳤|크레이지|대박", evidence):
                caption = "두 손으로 그린 놀라움" if two else "손짓까지 붙은 감탄"
            elif "?" in evidence:
                caption = "손부터 올라온 질문"
            if "과학" in evidence and two:
                caption = "과학을 말하다 두 손 번쩍"
        elif min(len(r["people"]), len(before["people"])) >= 3 and re.search(
            "선수|팀|맞대결|참가자", evidence
        ):
            tag = "lineup"
            caption = (
                "한 화면에 모인 선수들"
                if "선수" in evidence
                else "한자리에 모인 얼굴들"
            )
        elif len(r["people"]) == len(before["people"]) == 1 and matched(r, before):
            tag = "smile-candidate"
            caption = "입꼬리가 먼저 움직인다"
            if any("?" in w[2] and w[0] >= t for w in around):
                caption = "질문보다 먼저 번진 미소"
            elif re.search("아니|그런데|근데|하지만|반대", evidence):
                caption = "반론 사이로 새는 웃음"
        else:
            continue
        if contextual:
            line = " ".join(
                w[2].strip() for w in around if w[3] >= 0.65 and w[0] <= t + 0.45
            )
            if re.search(r"안녕하|반갑습|소개합니다|처음 뵙", evidence):
                continue
            if not line:
                continue
            if tag == "hands":
                if re.search("하나|둘|세 개|몇 개|첫째", line):
                    caption = "손으로 짚어 보는 순서"
                elif re.search("여기|저기|이쪽|저쪽|이렇게|요렇게", line):
                    caption = (
                        "말보다 빠른 시범" if "렇게" in line else "손끝이 가리킨 곳은?"
                    )
                elif re.search("아니|안 돼|잠깐|잠시", line):
                    caption = "잠깐, 손까지 나왔다"
                elif re.search("크기|얼마나|만큼|크게|길이", line):
                    caption = "손으로 가늠해 본 크기"
                elif "?" in line:
                    caption = "손짓까지 더한 질문"
                elif (
                    not two
                    and caption == "말에 힘을 싣는 손짓"
                    and not re.search("설명|발표|소개", line)
                ):
                    continue
            elif tag == "smile-candidate":
                if re.search("좋아|좋네|맛있|멋지|예쁘|최고", line):
                    caption = "말끝에 번지는 미소"
                elif re.search("처음|어색|부끄|민망", line):
                    caption = "살짝 웃어 보이고"
                elif "?" in line:
                    caption = "질문 끝에 슬쩍 미소"
                elif caption == "반론 사이로 새는 웃음":
                    caption = (
                        "말은 ‘아니’ 표정은 미소"
                        if "아니" in line
                        else "말 사이로 새는 미소"
                    )
                else:
                    caption = "슬며시 올라가는 입꼬리"
            # Prefer the spoken question over an inference about the speaker.
            if tag == "hands":
                phrase = []
                for a, b, token, p in around:
                    if a < t - 1.5 or p < 0.78:
                        phrase = []
                        continue
                    if a > t + 1.55:
                        break
                    phrase.append(token.strip())
                    if token.endswith("?") and a >= t - 0.15:
                        break
                    if token.endswith((".", "!", "?")):
                        phrase = []
                question = " ".join(phrase)
                if question.endswith("?"):
                    question = re.sub(
                        r"^.*?\b(제일|가장|얼마나|어떻게|어떤|왜) ", r"\1 ", question
                    )
                    question = re.sub(
                        r"^(있는데 |그런데 |그래서 |이미 )+", "", question
                    )
                    question = re.sub(
                        r"([가-힣]+)[이가] (뭐예요|뭔가요)\?$",
                        lambda m: (
                            m[1] + ("은?" if (ord(m[1][-1]) - 44032) % 28 else "는?")
                        ),
                        question,
                    )
                    question = re.sub(r" 수 있는 거예요\?$", " 수 있다?", question)
                    if 6 <= len(question) <= 19 and len(question.split()) >= 2:
                        caption = question
                elif caption in ("손끝이 가리킨 곳은?", "말보다 빠른 시범"):
                    continue
            # Spoken context can contradict a facial or hand signal.
            if re.search("망했|큰일|어떡|곤란|당황|실수", evidence):
                if tag != "smile-candidate":
                    continue
                caption = "웃고는 있지만… 어쩌지?"
            elif tag == "hands" and re.search("축하|박수|환영", evidence):
                caption = "축하의 손짓" if "축하" in evidence else "손을 들어 화답"
            elif tag == "hands" and re.search(
                r"어디 (가시|가세|가는)|잠깐만요|시간 되세", evidence
            ):
                caption = "일단 불러 세우기"
            elif tag == "hands" and re.search("몇 명|둘이|두 분|세 분", evidence):
                caption = "함께 온 일행일까?"
            elif (
                tag == "smile-candidate"
                and len(set(line.split())) < len(line.split())
                and len(set(line.split())) <= 2
            ):
                continue
        if any(p["cue"][3] == caption for p in proposals):
            continue
        start = t - 0.2
        end = min(start + 1.95, next((c for c in cuts if c > t), duration), duration)
        if end - start < max(1.15, len(caption) / 11):
            continue
        proposals.append(
            {
                "cue": [
                    round(start, 3),
                    round(end, 3),
                    "turn" if tag == "hands" else "reply",
                    caption,
                    "",
                ],
                "source": evidence,
                "signal": tag,
                "reviewOnly": True,
            }
        )
        previous = t
    return proposals


def paint(style, row, W, H, factor):
    from PIL import Image, ImageDraw

    import localfonts

    bg, warm, cool, _anchor = style["design"]
    color = warm if row["role"] in ("turn", "question", "figure") else cool
    ref = style.get("treatment")
    if ref:
        if ref.get("strap") and row["role"] != "speech":
            import scene_memory

            return scene_memory.aside(row["text"], ref, W, H, factor)
        import finishing_memory

        return finishing_memory.paint_reference(
            row["text"], ref, style.get("habits", {}), W, H, factor
        )
    size = round(67 * factor)
    text = row["text"]
    while size > 20:
        font = localfonts.font_for(None, size, True)
        if font.getlength(text) < W * 0.57:
            break
        size -= 2
    l, t, r, b = font.getbbox(text)
    pad = int(size * 0.52)
    w = r - l + pad * 2 + 12
    h = b - t + pad + 10
    card = Image.new("RGBA", (w, h))
    draw = ImageDraw.Draw(card)
    if style["name"] == "debate":
        draw.rounded_rectangle(
            (4, 5, w - 6, h - 1), radius=16, fill=bg, outline=color, width=3
        )
        draw.polygon([(0, 0), (pad + 3, 0), (0, pad + 3)], fill=color)
    elif style["name"] == "sports":
        draw.polygon([(16, 0), (w - 1, 0), (w - 17, h - 5), (0, h - 5)], fill=bg)
        draw.line((18, h - 5, w - 17, h - 5), fill=color, width=7)
    else:
        draw.rounded_rectangle((1, 1, w - 2, h - 2), radius=8, fill=bg)
        draw.line((pad, 1, w - pad, 1), fill=color, width=4)
    draw.text(((w - r + l) // 2 - l, (h - b + t) // 2 - t), text, font=font, fill=color)
    return card


def decide(src, lock, motion, mixed=True, protected=()):
    import av

    import align
    import studio as s

    words = s.read(src / "words.json")
    cuts = s.read(src / "cuts.json")
    with av.open(str(src / "picture.mp4")) as f:
        stream = f.streams.video[0]
        duration = stream.frames / float(stream.average_rate)
    import wave

    with wave.open(str(src / "program.wav"), "rb") as handle:
        audio_seconds = handle.getnframes() / handle.getframerate()
    if not motion or abs(motion[-1]["t"] - duration) > 0.6:
        raise ValueError("Check gesture sample coverage")
    theme_data = theme(lock, words)
    notes = reactions(words, motion, cuts, duration)
    hold = audition(
        words, cuts, align.energy(src / "program.wav"), audio_seconds, protected, mixed
    )
    return {
        "design": theme_data,
        "notes": notes,
        "script": [q["cue"] for q in notes],
        "decisions": hold,
        "silence": list(protected),
        "protect": [],
        "mixed": mixed,
        "approved_fx": [],
    }


def render(src, out, plan):
    from unittest.mock import patch

    import edit_pass as ep
    import studio as s

    style = plan["design"]
    if list(THEMES[style["name"]]) != style["design"]:
        raise ValueError("Style lock mismatch")
    if not plan["mixed"]:
        import wave

        import align

        with wave.open(str(src / "program.wav"), "rb") as handle:
            duration = handle.getnframes() / handle.getframerate()
        check = audition(
            s.read(src / "words.json"),
            s.read(src / "cuts.json"),
            align.energy(src / "program.wav"),
            duration,
            plan.get("silence", ()),
        )
        if check != plan["decisions"]:
            raise ValueError("Audio or timings changed. Regenerate the plan.")

    def artwork(row, p, design, color, W, H, factor=1):
        return paint(style, row, W, H, factor)

    def selected(*args):
        if plan["mixed"]:
            return []
        return [
            q
            for q in plan["decisions"]
            if q["play"] and not q["hold"] and q["at"] in plan.get("approved_fx", [])
        ]

    original = s.place

    def place(row, plate, W, H, p, *args):
        if style.get("treatment", {}).get("strap") and row["role"] != "speech":
            p = dict(p, y=0.68)
            return original(
                row, plate, W, H, p, *args[:-1], [*args[-1], (0, 0.77, 1, 0.23)]
            )
        return original(
            row,
            plate,
            W,
            H,
            dict(p, y=style.get("treatment", {}).get("center", style["design"][3])),
            *args,
        )

    with (
        patch.object(ep, "artwork", artwork),
        patch.object(ep, "propose", selected),
        patch.object(s, "place", place),
    ):
        ep.build(src, out, plan["script"], plan["protect"])
    s.dump(out / "decision-log.json", plan)


def main():
    import argparse
    import os

    import studio as s

    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("lock", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--dry-dialogue", action="store_true")
    p.add_argument("--approved", type=Path)
    args = p.parse_args()
    if args.approved:
        plan = s.read(args.approved)
        if plan["design"] != s.read(args.lock):
            raise ValueError("Review the series design")
        if not args.dry_dialogue:
            plan["mixed"] = True
        render(args.source, args.output, plan)
    else:
        motion = s.read(args.source / "motion.json")
        plan = decide(args.source, args.lock, motion, not args.dry_dialogue)
        with args.output.open("x") as f:
            json.dump(plan, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()

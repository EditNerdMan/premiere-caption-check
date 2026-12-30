"""Offline reference fitting and review-only cue recovery."""

import re

import numpy as np


def overlays(clean, master):
    """Aligned 256x144 luma pairs at 4 Hz. Exclude bugs and dialogue strap."""
    a, b = map(np.asarray, (clean, master))
    if a.shape != b.shape or a.ndim != 3 or a.shape[1:] != (144, 256) or len(a) < 4:
        raise ValueError("Check aligned frames")
    delta = np.abs(a[:, 22:111].astype(float) - b[:, 22:111].astype(float))
    valid = (np.median(delta, axis=(1, 2)) < 10) & (
        np.mean(delta > 40, axis=(1, 2)) < 0.22
    )
    if valid.mean() < 0.65:
        raise ValueError("Unreliable pair")
    # Require persistent local contrast, ignore isolated cut residuals.
    changed = delta > 54
    overlap = (changed[:-1] & changed[1:]).mean(axis=(1, 2))
    present = (overlap > 0.003) & valid[:-1] & valid[1:]
    return np.flatnonzero(present & ~np.r_[False, present[:-1]]) * 0.25025, valid


def features(words, x):
    times = []
    rows = []
    x = np.asarray(x, dtype=float)
    if len(x) < 100 or not np.isfinite(x).all() or np.ptp(x) < 0.3:
        return times, rows
    for i, (a, b, token, p) in enumerate(words):
        if p < 0.48 or b <= a:
            continue
        context = " ".join(w[2].strip() for w in words[max(0, i - 3) : i + 1])
        gap = max(0, words[i + 1][0] - b) if i + 1 < len(words) else 0
        for t in [a, b + 0.06]:
            k = round(t * 50)
            if k < 25 or k + 50 >= len(x):
                continue
            times.append(round(float(t), 3))
            rows.append(
                [
                    1.0,
                    float(t == a),
                    float(token.endswith("?")),
                    float("!" in context),
                    min(1, max(0, a - words[i - 1][1])) if i else 0.0,
                    float(
                        bool(
                            re.search(
                                r"^(네|와|아|오|어|헉|아니|진짜|뭐)[?!., ]*$",
                                token.strip(),
                            )
                        )
                    ),
                    float(
                        bool(
                            re.search(
                                "하지만|반전|설마|잠깐|사실|드디어|갑자기|그런데|근데",
                                context,
                            )
                        )
                    ),
                    float(
                        bool(
                            re.search("맞아요|그렇죠|맞습니다|그럼|감사|안녕", context)
                        )
                    ),
                    float(
                        any("?" in u[2] for u in words[i + 1 : i + 3] if u[0] - b < 1)
                    ),
                    float(np.std(x[k - 24 : k + 24]).clip(0, 5)),
                    float(
                        np.clip(
                            np.mean(x[k : k + 24])
                            - np.median(x[max(0, k - 150) : k + 50]),
                            -5,
                            5,
                        )
                    ),
                    float(
                        np.clip(
                            np.mean(x[k + 12 : k + 36]) - np.mean(x[k : k + 12]), -5, 5
                        )
                    ),
                    min(1, gap),
                    min(1, b - a),
                    float(p),
                    float("?" in context),
                    float(
                        bool(
                            re.search(
                                "아니|진짜|근데|갑자기|그런데|와우|어머|대박|어떻게|왜",
                                context,
                            )
                        )
                    ),
                    float(token.endswith((".", "!", "?"))),
                    np.clip((np.mean(x[k - 12 : k]) + 8) / 4, -2, 2),
                    np.clip(
                        (np.mean(x[k : k + 12]) - np.mean(x[k - 12 : k])) / 4, -2, 2
                    ),
                ]
            )
    return times, rows


def fit(samples):
    matrices = []
    labels = []
    for words, x, hits in samples:
        ts, rows = features(words, x)
        if not rows:
            continue
        matrices.extend(rows)
        labels.extend(any(abs(h - t) <= 0.5 for h in hits) for t in ts)
    if len(set(labels)) < 2:
        raise ValueError("Need matched and unmatched examples")
    X = np.asarray(matrices)
    y = np.asarray(labels, float)
    w = np.zeros(X.shape[1])
    for _ in range(15):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        reg = np.eye(len(w)) * 5
        w += np.linalg.solve(
            X.T @ (X * (p * (1 - p))[:, None]) + reg, X.T @ (y - p) - reg @ w
        )
    return w.round(6).tolist()


def recover(words, x, decisions, weights, protected=(), mixed=True):
    """No automatic playback, including when the source is dry."""
    if mixed:
        return []
    times, rows = features(words, x)
    if not rows:
        return []
    ranked = np.asarray(rows) @ np.asarray(weights)
    used = [r["at"] for r in decisions]
    out = []
    for i in np.argsort(-ranked, kind="stable"):
        t = times[i]
        if any(abs(t - b) < 1.6 for b in used) or any(
            a < t + 0.4 and b > t - 0.25 for a, b in protected
        ):
            continue
        nearby = [w for w in words if w[1] > t - 1.3 and w[0] < t + 1.0]
        if any(w[3] < 0.28 for w in nearby) or re.search(
            "사망|피해|추모|응급|사고|울음|사과|고통|부상|박수|웃음|하하",
            " ".join(w[2] for w in nearby),
        ):
            continue
        if sum(abs(t - q["at"]) < 6 for q in out) >= 2:
            continue
        out.append({"at": t, "why": "추가 청취 · 대사 겹침과 원음 확인", "play": False})
        used.append(t)
        if len(out) >= max(1, int(len(x) / 50 / 20)):
            break
    return sorted(out, key=lambda r: r["at"])


# Fitted only on isolated dialogue / event times. No source text or waveform.
WEIGHTS = [
    -2.286096,
    -0.045538,
    -0.534032,
    -0.453989,
    0.145376,
    0.02798,
    0.051332,
    0.196298,
    -0.092979,
    0.424097,
    -0.058822,
    0.041898,
    0.056633,
    -0.114758,
    -1.153482,
    0.844634,
    -0.043453,
    0.432232,
    -0.075213,
    0.285183,
]


def learn_style(clean, master):
    _hits, valid = overlays(clean, master)
    d = np.abs(clean.astype(float) - master.astype(float))
    upper = (d[:, 24:107] > 65).mean((1, 2))
    lower = (d[:, 110:137] > 65).mean((1, 2))
    # Ignore cuts and moving edges. Track how often the central picture changes
    # persist for at least three samples, outside the name and dialogue bar.
    central = (upper > 0.012) & valid
    sustained = central[:-2] & central[1:-1] & central[2:]
    density = float(sustained.sum() / max(1, valid.sum()))
    return {
        "samples": int(valid.sum()),
        "middle": round(density, 4),
        "lower": round(float(np.mean(lower[valid] > 0.025)), 4),
        "spacing": round(float(np.clip(12 - 45 * density, 5, 12)), 2),
    }


def write_beats(words, cuts, duration, notes, style=None):
    """Build short editorial beats. Preserve evidence for the reviewing editor."""
    style = style or {}
    spacing = float(style.get("spacing", 8))
    if not 5 <= spacing <= 12:
        raise ValueError("Invalid spacing")
    options = []
    for n in notes:
        text = n["cue"][3]
        if n["signal"] == "exchange" and text.startswith("망설임"):
            continue
        if re.search(
            "손짓|손으로|입꼬리|손부터|올라온|모인 얼굴|손까지|동원한|먼저 번진|손을 들어|미소|한 화면|가리킨|손끝|슬쩍|손을|일행|말에 힘|화답",
            text,
        ):
            continue
        options.append((2, n))
    for i, (a, b, token, p) in enumerate(words):
        if p < 0.68 or not 0.3 < a < duration - 1.8:
            continue
        # A spoken comparison can pay off several cuts later.
        if re.fullmatch(
            r"(죄송합니다|미안해요|미안합니다|인정합니다|포기합니다)[.!]*",
            token.strip(),
        ):
            prior_words = [w for w in words[max(0, i - 65) : i] if w[0] >= a - 14]
            source = " ".join(w[2].strip() for w in prior_words) + " " + token.strip()
            strong = " ".join(w[2].strip() for w in prior_words if w[3] >= 0.78)
            comparison = re.search(r"(?:^| )([가-힣]{1,5})보다 (?:더 )?빠", strong)
            if (
                comparison
                and strong.count(comparison[1]) >= 2
                and not re.search(
                    "사망|사고|피해|부상|폭력|장례|추모|고통|유족|사과문|혐의|잘못",
                    source,
                )
            ):
                action = (
                    "사과"
                    if token.strip().startswith(("죄송", "미안"))
                    else "인정"
                    if "인정" in token
                    else "포기"
                )
                end = min(
                    a + 1.85, next((c for c in cuts if c > a), duration), duration
                )
                if end - a >= 1.15:
                    options.append(
                        (
                            5,
                            {
                                "cue": [
                                    a,
                                    end,
                                    "reply",
                                    f"{comparison[1]}보다 빠른 건 {action}",
                                    "",
                                ],
                                "signal": "callback",
                                "source": source,
                                "reviewOnly": True,
                            },
                        )
                    )
        group = [
            w
            for w in words[max(0, i - 8) : i + 5]
            if w[1] > a - 3.8 and w[0] < a + 1.45
        ]
        context = " ".join(w[2].strip() for w in group)
        if re.search("사망|사고|추모|다쳤|피해|부상|고통|위험|전사|죽음|장례", context):
            continue
        prior = " ".join(w[2].strip() for w in group if w[0] <= a and w[3] > 0.6)
        key = token.strip()
        line = ""
        if re.search("실수로|우연히|뜻밖에", key):
            line = (
                "계획엔 없던 발견"
                if re.search("개발|발견|만들", context)
                else "뜻밖의 전개"
            )
        elif re.search("그런데|하지만|근데|오히려|반대로", key) and re.search(
            "안 돼|아니|없|못", context
        ):
            line = "여기서 생긴 변수"
        elif re.search("처음|최초", key) and re.search(
            "도전|해보|해 보|해봤|해 봤", context
        ):
            line = "첫 도전, 결과는?"
        elif re.search("정답|맞았|맞혔", key) and re.search(
            "맞습니다|정답입니다|맞혔|맞았어요", context
        ):
            line = "정답을 짚었다!"
        elif re.search("결국|드디어|마침내", key) and re.search("성공|해냈", context):
            line = "기다리던 순간, 드디어 성공"
        elif re.search("얼마나|몇 개|몇 명|몇 년|몇 번|몇 살", prior) and key.endswith(
            "?"
        ):
            line = "숫자로 보면 어떨까?"
        elif re.search("요즘으로|지금으로|비유하면|예를", key) and re.search(
            "치면|비유|들면|들어", context
        ):
            line = "조금 더 쉽게 풀어보면?"
        elif key in ("왜", "어떻게", "무엇을", "뭘") and "?" in context:
            phrase = []
            for w in group:
                if w[0] < a:
                    continue
                if w[3] < 0.72:
                    break
                phrase.append(w[2].strip())
                if phrase[-1].endswith("?"):
                    break
            compact = " ".join(phrase)
            if 6 <= len(compact) <= 18 and compact.endswith("?"):
                line = compact
        spoken = " ".join(w[2].strip() for w in group if w[3] >= 0.8)
        discovery = re.search(
            r"([가-힣]{1,6}[을를]) 만들다가 (?:우연히|실수로) ([가-힣]{2,6})[을를] (?:개발|발견)",
            spoken,
        )
        if discovery and key in ("우연히", "실수로"):
            line = f"{discovery[1]} 만들다 만난 {discovery[2]}"
        if not line and key.endswith("?"):
            subject = re.findall(
                r"(?:^| )([가-힣]{2,7})(?:은|는|이|가|을|를|에) ", prior
            )
            if subject and not re.search(
                "어떻|이렇|저렇|그렇|있었|우리|여기|혹시|어떤", subject[-1]
            ):
                focus = subject[-1]
                if re.search("비결|방법|어떻게", prior):
                    line = f"{focus}, 그 방법은?"
                elif re.search("왜|이유|어째서", prior):
                    line = f"{focus}, 그 이유는?"
        if not line:
            continue
        end = min(a + 2.35, next((c for c in cuts if c > a), duration), duration)
        if end - a < max(1.3, len(line) / 10):
            continue
        options.append(
            (
                3,
                {
                    "cue": [float(a), float(end), "turn", line, ""],
                    "signal": "story",
                    "source": context,
                    "reviewOnly": True,
                },
            )
        )
    result = []
    for _, n in sorted(options, key=lambda r: (-r[0], r[1]["cue"][0])):
        t = n["cue"][0]
        if any(
            abs(t - z["cue"][0]) < spacing or z["cue"][3] == n["cue"][3] for z in result
        ):
            continue
        result.append(n)
    return sorted(result, key=lambda n: n["cue"][0])


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    import show_pass

    parser = argparse.ArgumentParser(description="Add pair statistics to a series lock")
    for arg in ("clean", "master", "lock", "destination"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    if not args.lock.is_file():
        raise ValueError("Existing design lock required")
    profile = show_pass.theme(args.lock, [])
    profile["paired"] = learn_style(
        np.load(args.clean, allow_pickle=False),
        np.load(args.master, allow_pickle=False),
    )
    with args.destination.open("x") as f:
        json.dump(profile, f)


def merge_topics(notes, ideas, cuts, duration, spacing):
    result = list(notes)
    patterns = set()
    for idea in ideas:
        pattern = re.sub(r"^(왜 )?[가-힣]+", r"\1…", idea["text"])
        if pattern in patterns:
            continue
        start = idea["at"]
        end = min(
            start + 2.45, next((c for c in cuts if c > start), duration), duration
        )
        if start < 0 or end - start < max(1.6, len(idea["text"]) / 10):
            continue
        if any(
            abs(n["cue"][0] - start) < spacing or n["cue"][3] == idea["text"]
            for n in result
        ):
            continue
        patterns.add(pattern)
        result.append(
            {
                "cue": [start, end, "feature", idea["text"], ""],
                "source": idea["source"],
                "signal": "topic",
                "reviewOnly": True,
            }
        )
    return sorted(result, key=lambda n: n["cue"][0])


def screen_guard(notes, vision):
    """Hold cues on a persistent subtitle strip, never remove source graphics."""
    keep = []
    held = []
    for n in notes:
        a, b = n["cue"][:2]
        rows = [r for r in vision if a <= r["t"] < b]
        count = sum(
            any(
                y >= 0.75 and width >= 0.18 and height <= 0.14
                for x, y, width, height in r.get("text", [])
            )
            for r in rows
        )
        if count >= 2 and count >= 0.5 * len(rows):
            held.append(n)
        else:
            keep.append(n)
    return keep, held

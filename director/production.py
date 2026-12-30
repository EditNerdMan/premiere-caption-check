"""Local programme-specific styling, transcript review and sparse sound decisions."""

import math
import re
from statistics import median


def train(rows, show, examples=()):
    import intent
    import learn

    if not show.strip() or not rows or any(len(ep) < 10 for ep in rows):
        raise ValueError("Provide a named programme with matched graphics")
    profile = learn.fit(rows)
    import treatment

    profile["geometry"] = treatment.learn(rows)
    profile["intent"] = intent.fit(rows)
    profile["show"] = show
    style = {}
    for design in range(1, 6):
        subset = [r for ep in rows for r in ep if r["design"] == design]
        if len(subset) < 5:
            continue
        g = learn.summary(subset)
        style[str(design)] = {
            k: g[k] for k in ["x", "y", "height", "color", "fonts", "count"]
        }
    profile["layers"] = {"shadow": 0.045, "outline": 0.055}
    profile["treatments"] = style
    # Store aggregate punctuation preferences only.
    samples = [
        t.strip() for t in examples if len(t.strip()) >= 3 and len(t.strip()) <= 18
    ]
    if samples:
        profile["phrasing"] = {
            "limit": round(median(map(len, samples))),
            "question": sum(t.endswith("?") for t in samples) / len(samples),
            "ellipsis": sum("…" in t or ".." in t for t in samples) / len(samples),
        }
    return profile


def style(p, design):
    g = p.get("treatments", {}).get(str(design))
    if not g:
        return p
    from localfonts import installed

    return {
        **p,
        "x": 0.5 if p.get("brief", {}).get("center") else g["x"],
        "y": g["y"],
        "font": next((x for x in g["fonts"] if x in installed()), p.get("font")),
        "heights": dict.fromkeys(["display", "lower"], g["height"]),
        "colors": [g["color"]] if g["color"] else p["colors"],
    }


def refine(rows, words, fps, total):
    from bisect import bisect_left

    indexed = sorted((round(w[0] * fps), i) for i, w in enumerate(words))
    review = []
    for i, r in enumerate(rows):
        raw = r["text"]
        text = re.sub(r"\s+([,.?!…])", r"\1", re.sub(r"[ \t]+", " ", raw.strip()))
        text = re.sub(r"(?<!\.)\.{2,}(?!\.)", "…", text)
        text = re.sub(
            r"([가-힣])\s+(입니다|인가요|이에요|예요)(?=[?.!… ]|$)", r"\1\2", text
        )
        tags = ["decode"] if "�" in text else []
        if text != raw:
            tags.append("format")
        probs = [
            float(words[j][3])
            for _, j in indexed[
                bisect_left(indexed, (r["start"],)) : bisect_left(indexed, (r["end"],))
            ]
        ]
        if re.search(r"[a-zA-Z]{3,}", text) and probs and min(probs) < 0.4:
            tags.append("foreign")
        if i and rows[i - 1]["text"] == text:
            tags.append("repeat")
        if probs and min(probs) < 0.18:
            tags.append("listen")
        if i == len(rows) - 1 and re.search("시청해|다음 영상|구독|좋아요", text):
            tags.append("outro")
        boundary = rows[i + 1]["start"] - 1 if i + 1 < len(rows) else total
        extra = min(
            boundary - r["end"],
            round(0.45 * fps),
            math.ceil(fps * len(text) / 12) - (r["end"] - r["start"]),
        )
        if extra > 0:
            r["end"] += extra
        if tags or extra > 0:
            review.append(
                {
                    "frame": r["start"],
                    "before": raw,
                    "after": text,
                    "flags": tags,
                    "extended": max(0, extra),
                }
            )
        r["text"] = text
        if tags:
            r["check"] = " ".join([r.get("check", ""), *tags]).strip()
    return review


def propose(ideas, p, votes):
    pattern = p.get("phrasing", {})
    limit = max(7, min(16, pattern.get("limit", 13)))
    for idea in ideas:
        if not idea.get("quote"):
            continue
        key = idea["reason"]
        phrase = idea["suggestion"]
        terms = re.findall("[가-힣]{2,}", idea["quote"])
        prior = idea.get("before", "")
        repeated = next((w for w in terms if w in prior and len(w) >= 3), None)
        if repeated:
            phrase = "또 " + repeated + "?"
        elif key == "answer" and "?" in prior and terms:
            phrase = "대답은 " + terms[-1]
        elif key == "turn" and pattern.get("ellipsis", 0) > 0.05:
            phrase = "그런데…"
        if len(phrase) > limit and len(terms) > 1:
            compact = " ".join(terms[-2:])
            if len(compact) <= limit:
                phrase = compact
        idea["suggestion"] = phrase
        idea["lengthGuide"] = limit
        idea["reviewOnly"] = True
        idea["previousVotes"] = votes.get(key, {})


def shortlist(events, profile):
    """Rank brief effects by learned support, suppress weak and crowded hits."""
    threshold = profile.get("minEffectScore", 0.56)
    if not 0 <= threshold <= 1:
        raise ValueError("Invalid sound threshold")
    chosen = []
    for e in sorted(events, key=lambda x: (x["manual"], x["score"]), reverse=True):
        if not e["selected"]:
            continue
        if e["manual"]:
            reason = "editor"
        elif e["score"] < threshold:
            reason = "weak"
        elif e["role"] == "talk" and e["beat"] == "flow/steady":
            reason = "dialogue"
        elif any(abs(e["at"] - t) < max(3, profile["gap"] * 0.65) for t in chosen):
            reason = "spacing"
        else:
            reason = "accent"
        e["choice"] = reason
        e["selected"] = reason in ("editor", "accent")
        if e["selected"]:
            chosen.append(e["at"])


def validate_edit(base, edited):
    if len(base) != len(edited) or any(
        (a["start"], a["end"]) != (b["start"], b["end"]) for a, b in zip(base, edited)
    ):
        raise ValueError("Revision timing does not match this package")

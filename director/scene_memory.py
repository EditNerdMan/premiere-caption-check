"""Local, scene-level evidence. Do not ship text, frames or profile data."""

import itertools
import re
import statistics
from collections import Counter, defaultdict
from difflib import SequenceMatcher

import numpy as np
from PIL import Image, ImageDraw

import finishing_memory as fm


def slim(text):
    return re.sub("[^가-힣a-z0-9]", "", text.lower())


def measure_card(row, observation, image):
    """Only estimate a light, outlined strap from time- and text-matched samples."""
    if not row["at"] <= observation["time"] < row["end"] or len(slim(row["text"])) < 5:
        return None
    pixels = np.asarray(image.convert("RGB")).astype(int)
    h, w = pixels.shape[:2]
    for box in observation["boxes"]:
        x, y, b, d = box["rect"]
        if y < 0.68 or b < 0.12 or not 0.02 < d < 0.1 or box["confidence"] < 0.4:
            continue
        if SequenceMatcher(None, slim(row["text"]), slim(box["text"])).ratio() < 0.82:
            continue
        crop = pixels[int(y * h) : int((y + d) * h), int(x * w) : int((x + b) * w)]
        if not crop.size:
            continue
        whites = crop[crop.min(2) > 225]
        blacks = crop[crop.max(2) < 65]
        if len(whites) < crop.size / 9 or len(blacks) < 20:
            continue
        band = pixels[:, int(0.32 * w) : int(0.78 * w)]
        blue = (band[:, :, 2] - band[:, :, 0] > 65) & (
            band[:, :, 1] - band[:, :, 0] > 40
        )
        lines = np.flatnonzero(blue.mean(1) > 0.65)
        center = y + d / 2
        above = lines[(lines / h < center - 0.02) & (lines / h > center - 0.07)]
        below = lines[(lines / h > center + 0.02) & (lines / h < center + 0.07)]
        if not len(above) or not len(below):
            continue
        top, bottom = above[-1], below[0]
        edge = band[[top, bottom]]
        return {
            "fill": np.median(blacks, axis=0).tolist(),
            "background": np.median(whites, axis=0).tolist(),
            "edge": np.median(edge, axis=(0, 1)).tolist(),
            "center": (top + bottom) / 2 / h,
            "height": d,
            "bar": (bottom - top) / h,
            "font": row["fonts"][0] if row["fonts"] else "",
        }
    return None


def card_profile(samples):
    if len(samples) < 6:
        raise ValueError("Too few verified reference frames")
    out = {
        k: float(statistics.median(r[k] for r in samples))
        for k in ("center", "height", "bar")
    }
    for k in ["fill", "background", "edge"]:
        out[k] = "#" + "".join(
            f"{round(v):02x}" for v in np.median([r[k] for r in samples], axis=0)
        )
    out.update(
        samples=len(samples),
        font=Counter(r["font"] for r in samples).most_common(1)[0][0],
        strap=True,
    )
    return out


def resolve_font(name, installed):
    def key(s):
        return re.sub(r"otf|ttf|[ _-]", "", s.lower())

    if name in installed:
        return name
    names = [s for s in installed if key(s) == key(name)]
    return names[0] if len(names) == 1 else None


def strap(text, ref, W, H, factor):
    import localfonts

    if not 0.04 <= ref["bar"] <= 0.14 or not re.fullmatch(
        "#[0-9a-fA-F]{6}", ref["background"]
    ):
        raise ValueError("Check reference bar")
    name = resolve_font(ref["font"], localfonts.installed())
    h = round(ref["bar"] * H * factor)
    width = round(W * 0.74 * factor)
    size = round(h * 0.73)
    while size > 18:
        font = localfonts.font_for(name, size, True)
        if font.getlength(text) < width - h * 1.4:
            break
        size -= 2
    x, y, r, b = font.getbbox(text)
    if r - x >= width - h or b - y >= h:
        raise ValueError("Caption does not fit")
    img = Image.new("RGBA", (width, h))
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        (0, 0, width - 1, h - 1),
        radius=h // 2,
        fill=ref["background"],
        outline=ref["edge"],
        width=max(2, round(h * 0.05)),
    )
    draw.text(
        ((width - r - x) // 2, (h - b - y) // 2), text, font=font, fill=ref["fill"]
    )
    return img


def signals(motion, t):
    """Two consecutive observations are required. A hand or mouth is not intent."""
    frames = [r for r in motion if abs(r["t"] - t) <= 1.15]
    raised = smile = False
    for a, b in itertools.pairwise(frames):
        if not 0 < b["t"] - a["t"] <= 0.31:
            continue
        raised |= any(
            abs(x[0] - y[0]) < 0.16 and min(x[2], y[2]) > 0.025
            for x in a["hands"]
            for y in b["hands"]
        )
        smile |= any(
            abs(x[0] - y[0]) < 0.09
            and abs(x[1] - y[1]) < 0.08
            and all(
                abs(p[7]) < 0.9 and p[4] > 0.31 and p[6] > 0.007 and p[5] < 0.14
                for p in (x, y)
            )
            for x in a["people"]
            for y in b["people"]
        )
    return (
        "both"
        if raised and smile
        else "hand"
        if raised
        else "smile"
        if smile
        else "neutral"
    )


def scene(words, motion, t):
    near = [w for w in words if w[1] > t - 2.7 and w[0] < t + 1.2]
    line = " ".join(w[2].strip() for w in near)
    tag = signals(motion, t)
    return {
        "at": t,
        "line": line,
        "signal": tag,
        "uncertain": not near or any(w[3] < 0.35 for w in near),
        "speech": any(w[0] - 0.12 < t < w[1] + 0.06 for w in near),
        "sensitive": bool(fm.RISK.search(line)),
    }


def connect(pairs, words, motion, events, readings, originals=()):
    """Use uniform scene samples for rates. OCR may use a separate subset."""
    already = {round(o["time"], 1): o["boxes"] for o in originals}
    table = {round(o["time"], 1): o["boxes"] for o in readings}
    out = []
    for p in pairs:
        if p["error"] >= 16 or p["margin"] <= 7:
            continue
        t = p["master"]
        data = scene(words, motion, p["at"])
        boxes = table.get(round(t, 1))
        candidates = (
            []
            if boxes is None
            else [
                b
                for b in boxes
                if b["confidence"] >= 0.5
                and b["rect"][1] > 0.17
                and 2 <= len(slim(b["text"])) <= 28
            ]
        )
        if originals:
            existing = already.get(round(p["at"], 1))
            if existing is None:
                boxes = None
                candidates = []
            else:
                candidates = [
                    b
                    for b in candidates
                    if not any(
                        SequenceMatcher(None, slim(b["text"]), slim(a["text"])).ratio()
                        >= 0.65
                        for a in existing
                    )
                ]
        nearest = min(events, key=lambda e: abs(e["at"] - t), default=None)
        fx = nearest if nearest and abs(nearest["at"] - t) <= 0.5 else None
        out.append(
            dict(
                data, master=t, observed=boxes is not None, labels=candidates, effect=fx
            )
        )
    return out


def fit(rows):
    groups = defaultdict(list)
    for r in rows:
        if r["line"] and not r["sensitive"]:
            groups[r["signal"]].append(r)
    model = {}
    for name, items in groups.items():
        hits = [r for r in items if r["effect"]]
        labels = [
            b["text"]
            for r in items
            for b in r["labels"]
            if slim(b["text"]) not in slim(r["line"])
        ]
        model[name] = {
            "n": len(items),
            "hits": len(hits),
            "short": sum(len(slim(x)) <= 6 for x in labels),
            "labels": len(labels),
            "question": sum("?" in x for x in labels),
            "band": Counter(r["effect"]["band"] for r in hits).most_common(1)[0][0]
            if hits
            else None,
            "offset": statistics.median(r["effect"]["at"] - r["master"] for r in hits)
            if hits
            else None,
        }
    return model


def sound_review(data, model, mixed):
    stat = model.get(data["signal"], {})
    reasons = []
    if mixed:
        reasons.append("existing-mix")
    for name in ("speech", "sensitive", "uncertain"):
        if data[name]:
            reasons.append(name)
    base = model.get("neutral", {})
    baseline = (base.get("hits", 0) + 1) / (base.get("n", 0) + 2)
    rate = (stat.get("hits", 0) + 1) / (stat.get("n", 0) + 2)
    if (
        stat.get("n", 0) < 12
        or stat.get("hits", 0) < 4
        or rate < max(0.14, 1.4 * baseline)
    ):
        reasons.append("weak-history")
    return {
        "at": data["at"],
        "hold": reasons,
        "band": None if reasons else stat["band"],
        "play": False,
    }


def write(data, model):
    line = data["line"]
    tag = data["signal"]
    if data["uncertain"] or data["sensitive"]:
        return None
    stat = model.get(tag, {})
    if stat.get("n", 0) < 4:
        return None
    short = stat["labels"] >= 3 and stat["short"] * 2 >= stat["labels"]
    if tag in ("both", "smile"):
        if re.search("아니|안 웃|진지|절대|정색", line):
            return "입꼬리 실토" if short else "입꼬리가 먼저 실토"
        if re.search("비밀|모르겠|글쎄|말 못", line):
            return "표정은 공개" if short else "대답 대신 새어 나온 웃음"
        if re.search("맞아|그렇죠|맞죠|인정", line):
            return "미소로 한 표"
    if tag in ("both", "hand"):
        if re.search("이만큼|이렇게|요만큼|얼마나|크기|작은", line):
            return "손이 줄자" if short else "때마침 등장한 인간 줄자"
        if re.search("제가|저요|저부터|먼저", line):
            return "손이 먼저 출석"
    if re.search("잠깐|잠시만", line) and re.search(
        "말을? 바꿀|취소|철회|다시 말할|없던 걸로", line
    ):
        return "방금 그 말, 회수합니다"
    if re.search("분명|확실|자신 있", line) and re.search("아마|같은데|모르겠", line):
        return "확신 끝에 붙은 물음표"
    return None


def proposals(words, motion, cuts, duration, profile, mixed):
    notes = []
    reviews = []
    used = set()
    last = -10
    for t in sorted({round(f["t"]) for f in motion}):
        if t < last + 6 or t < 1 or t >= duration - 1.5:
            continue
        data = scene(words, motion, t)
        text = write(data, profile)
        if not text or text in used:
            continue
        end = min(t + 2.2, next((c for c in cuts if c > t), duration))
        if end - t < max(1.45, len(text) / 10):
            continue
        notes.append(
            {
                "cue": [t, end, "reply", text, ""],
                "source": data["line"],
                "signal": "scene-" + data["signal"],
                "reviewOnly": True,
            }
        )
        reviews.append(sound_review(data, profile, mixed))
        last = t
        used.add(text)
    return notes, reviews


def trim(notes):
    """Avoid repeating the dialogue or treating a proverb as a real event."""
    keep = []
    held = []
    for note in notes:
        cue = list(note["cue"])
        text = cue[3]
        line = note["source"]
        reason = None
        if text.endswith(", 그 이유는?") and text.split(",")[0].endswith(
            ("시", "이유", "하는", "되는")
        ):
            reason = "incomplete-question"
        elif re.search(r"노\s*코멘트", line) and "왜" in line:
            cue[3] = "묵비권은 잠시만"
        elif "타이밍" in line and "놓" in line:
            cue[3] = "타이밍은 한발 먼저"
        elif "하이라이트" in line and re.search("풀 버전|풀버전", line):
            cue[3] = "남의 베스트 컷 vs 내 무편집본"
        elif "마음" in line and "반대로" in line and "없" in line:
            cue[3] = "엇갈린 마음의 시차"
        elif text.startswith("또 나온 말,") or text.endswith("그 방법은?"):
            reason = "empty-repetition"
        elif "성공" in text and re.search("어머[니다]|속담|실패", line):
            reason = "proverb"
        elif text == "입꼬리가 먼저 실토" and not re.search("웃|진지|정색", line):
            reason = "unproven-intent"
        elif slim(text) and slim(text) in slim(line):
            reason = "verbatim"
        elif note["signal"] == "archive-beat" and not note.get("setup"):
            reason = "generic-transition"
        if len(cue[3]) > 10 * (cue[1] - cue[0]):
            reason = "reading-speed"
        if reason:
            held.append(dict(note, reason=reason))
        else:
            keep.append(dict(note, cue=cue))
    return keep, held


def aside(text, ref, W, H, factor):
    """Separate a short editorial comment from the existing speaker strap."""
    import localfonts

    name = resolve_font(ref["font"], localfonts.installed())
    for size in range(round(H * 0.077 * factor), 20, -2):
        font = localfonts.font_for(name, size, True)
        if font.getlength(text) < W * 0.63:
            break
    border = max(3, round(size * 0.054))
    x, y, r, b = font.getbbox(text, stroke_width=border)
    img = Image.new("RGBA", (r - x + 20, b - y + 20))
    draw = ImageDraw.Draw(img)
    draw.text(
        (10 - x, 10 - y),
        text,
        font=font,
        fill="#FFF5BB",
        stroke_width=border,
        stroke_fill="#182431",
    )
    return img


def main():
    """Fit only from the operator's explicitly selected local training files."""
    import argparse
    import json
    import os
    from pathlib import Path

    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("series", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    def read(path):
        return json.loads(path.read_text(encoding="utf8"))

    style = read(args.series)
    spec = read(args.manifest)

    def source(name):
        return read(args.manifest.parent / spec[name])

    rows = connect(
        *(
            source(key)
            for key in ("pairs", "words", "motion", "events", "readings", "originals")
        )
    )
    if not rows:
        raise ValueError("No reliable matches")
    style["scenes"] = fit(rows)
    if spec.get("cards"):
        samples = []
        for pair in spec["cards"]:
            root = args.manifest.parent / pair["images"]
            observations = read(root / "observations.json")
            titles = read(args.manifest.parent / pair["titles"])
            for i, (title, obs) in enumerate(zip(titles, observations, strict=True)):
                with Image.open(root / f"{i}.png") as img:
                    sample = measure_card(title, obs, img)
                    if sample:
                        samples.append(sample)
        style["treatment"] = card_profile(samples)
    with args.output.open("x", encoding="utf8") as dest:
        json.dump(style, dest, ensure_ascii=False, allow_nan=False)


if __name__ == "__main__":
    main()

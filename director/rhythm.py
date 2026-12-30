"""Learn timing distributions from aligned, isolated effects. Never train at inference."""

import math
import re
from bisect import bisect_left
from collections import Counter, defaultdict
from statistics import median


def moment(text, role):
    for name, pattern in [
        ("laugh", "하하|ㅎㅎ|ㅋㅋ|웃음|웃겨"),
        ("surprise", "헉|세상에|설마|대박|진짜[?!]|깜짝"),
        ("turn", "그런데|하지만|반전|알고 보니"),
        ("tension", "긴장|조마조마|위험|무섭"),
        ("question", r"\?"),
    ]:
        if re.search(pattern, text):
            return name
    return role if role in ("reply", "reaction", "question") else "speech"


def anchors(rows, labels, fps):
    end = 0
    for i, (r, l) in enumerate(zip(rows, labels, strict=True)):
        if r["start"] != l["frame"] or not end <= r["start"] < r["end"]:
            raise ValueError("Unaligned cue")
        gap = (r["start"] - end) / fps
        end = r["end"]
        if "decode" in r.get("check", "") or "�" in r["text"]:
            continue
        tag = moment(r["text"], l["role"])
        for side, space in [
            ("start", gap),
            ("end", (rows[i + 1]["start"] - end) / fps if i + 1 < len(rows) else 0),
        ]:
            key = side + ("/pause" if space >= 0.4 else "/flow")
            yield r, tag, r[side] / fps, [key + "/" + tag, key, side]


def train(episodes):
    seen = set()
    counts = Counter()
    offsets = defaultdict(list)
    for identity, rows, labels, hits, fps in episodes:
        if not identity or identity in seen:
            raise ValueError("Duplicate episode")
        seen.add(identity)
        events = sorted((float(h["t"]), h["band"]) for h in hits)
        if any(
            not math.isfinite(t) or t < 0 or b not in ("low", "mid", "high")
            for t, b in events
        ):
            raise ValueError("Invalid effect")
        times = [t for t, b in events]
        for _, _, t, keys in anchors(rows, labels, fps):
            counts.update(keys)
            i = bisect_left(times, t)
            closest = min(
                events[max(0, i - 1) : i + 1], key=lambda x: abs(x[0] - t), default=None
            )
            if closest and abs(closest[0] - t) <= 0.8:
                for k in keys:
                    offsets[k].append((closest[0] - t, closest[1]))
    if not offsets:
        raise ValueError("No aligned events")
    stats = {}
    for key, data in offsets.items():
        if counts[key] < 12 or len(data) < 3:
            continue
        center = max(
            (i / 20 for i in range(-12, 13)),
            key=lambda c: (sum(abs(x - c) <= 0.22 for x, _ in data), -abs(c)),
        )
        near = [(x, b) for x, b in data if abs(x - center) <= 0.22]
        stats[key] = {
            "n": counts[key],
            "matches": len(near),
            "offset": round(median(x for x, b in near), 4),
            "band": Counter(b for x, b in near).most_common(1)[0][0],
        }
    if not stats:
        raise ValueError("Insufficient timing support")
    return {"version": 1, "episodes": len(seen), "stats": stats}


def select(rows, labels, fps, model, limit, bank=None):
    import intent

    if model.get("version") != 1 or limit < 0:
        raise ValueError("Invalid timing model")
    options = []
    for r, tag, t, keys in anchors(rows, labels, fps):
        for key in keys:
            g = model["stats"].get(key)
            if not g:
                continue
            score = g["matches"] / (g["n"] + 30)
            at = round(t + g["offset"], 4)
            if not math.isfinite(at) or abs(g["offset"]) > 0.81:
                raise ValueError("Invalid offset")
            if 0 <= at < rows[-1]["end"] / fps:
                options.append(
                    {
                        "frame": r["start"],
                        "at": at,
                        "band": g["band"],
                        "context": key,
                        "role": tag,
                        "support": g["n"],
                        "score": round(score, 6),
                        "reviewOnly": True,
                    }
                )
            break
    kept = []
    for item in sorted(options, key=lambda x: -x["score"]):
        if len(kept) >= limit:
            break
        if all(
            item["frame"] != a["frame"] and abs(item["at"] - a["at"]) >= 6 for a in kept
        ):
            kept.append(item)
    prior = []
    for item in sorted(kept, key=lambda a: a["at"]):
        sound = intent.soundfile(bank, item["band"], item["role"], prior)
        item["file"] = sound.name if sound and sound.is_file() else None
    return sorted(kept, key=lambda x: x["at"])


def fit_folders(samples):
    import hashlib
    from fractions import Fraction

    import stems
    import studio as s

    episodes = []
    for path in samples:
        meta = s.read(path / "ready.json")
        fps = float(Fraction(meta["rate"]))
        rows = meta["graphics"]
        for r in rows:
            r["check"] = "decode" if r["start"] in meta["flags"] else ""
        with open(path / "program.wav", "rb") as f:
            identity = hashlib.file_digest(f, "sha256").hexdigest()
        hits = stems.measure(
            path / "reference-effects.wav", path / "program.wav", meta["frames"] / fps
        )["hits"]
        episodes.append((identity, rows, s.read(path / "direction.json"), hits, fps))
    return train(episodes)


if __name__ == "__main__":
    import json
    import os
    import sys
    from pathlib import Path

    os.umask(0o077)
    model = fit_folders([Path(x) for x in sys.argv[2:]])
    with open(sys.argv[1], "x") as f:
        json.dump(model, f, indent=2)

"""Rescue unresolved source cues with two time resolutions and an order guard."""

import argparse
from pathlib import Path

import numpy as np

import conform
import studio


def features(path):
    x = studio.pcm(path, 8000)

    def env(x, n):
        return np.log(
            1e-10
            + np.mean(x[: len(x) // n * n].reshape(-1, n).astype(float) ** 2, axis=1)
        )

    return env(x, 160), env(np.diff(x), 40)


def search(ref, query, at, radius, guard):
    lo = max(0, at - radius)
    w = ref[lo : at + len(query) + radius]
    n = len(query)
    if n < 30 or len(w) < n or query.std() < 0.2:
        return None

    def sums(z):
        v = np.cumsum(np.r_[0.0, z], dtype=float)
        return v[n:] - v[:-n]

    scale = np.sqrt(np.maximum(0.04, sums(w * w) / n - (sums(w) / n) ** 2))
    q = np.correlate(w, query - query.mean()) / (n * query.std() * scale)
    j = int(q.argmax())
    others = q[np.abs(np.arange(len(q)) - j) > guard]
    if not len(others) or not np.isfinite(q).all():
        return None
    return j + lo - at, round(float(q[j]), 4), round(float(q[j] - others.max()), 4)


def locate(reference, source, cue, fps):
    left = cue["start"] / fps
    right = cue["end"] / fps
    a = max(0, round((left - 2) * 50))
    b = round((right + 2) * 50)
    match = search(reference[0], source[0][a:b], a, 200 * 50, 24)
    if not match or match[1] < 0.60 or match[2] < 0.13:
        return None, "ambiguous"
    shift = match[0] * 4
    a = round(left * 200)
    b = round(right * 200)
    hit = search(reference[1], source[1][a:b], a + shift, 100, 9)
    if not hit or abs(hit[0]) > 5 or hit[1] < 0.55 or hit[2] < 0.09:
        return None, "unconfirmed"
    d = (shift + hit[0]) / 200
    pts = [left, right]
    if "fxSeconds" in cue:
        pts.append(cue["fxSeconds"])
    if min(pts) + d < 0 or max(pts) + d > len(reference[0]) / 50:
        return None, "range"
    if "fxSeconds" in cue and not left - 0.1 <= cue["fxSeconds"] <= right + 0.55:
        return None, "effect-boundary"
    row = {
        **cue,
        "start": round((left + d) * fps),
        "end": round((right + d) * fps),
        "shift": d,
        "correlation": [match[1], hit[1]],
    }
    if "fxSeconds" in row:
        row["fxSeconds"] = round(row["fxSeconds"] + d, 5)
    return row, "matched"


def recover(cues, report, fps, total, reference, source):
    if not 1 <= fps <= 240 or total <= 0:
        raise ValueError("Invalid rate or duration")
    rows = [{**r, "sourceIndex": i} for i, r in enumerate(cues)]
    if any(
        not 0 <= r["start"] < r["end"] or (i and rows[i - 1]["end"] > r["start"])
        for i, r in enumerate(rows)
    ):
        raise ValueError("Expected sorted, disjoint cues")
    fixed, pending = conform.relocate(rows, report, fps, total)
    accepted = list(fixed)
    review = []
    for r in pending:
        c, reason = locate(reference, source, r, fps)
        if c:
            low = max(
                (x["end"] for x in accepted if x["sourceIndex"] < r["sourceIndex"]),
                default=0,
            )
            high = min(
                (x["start"] for x in accepted if x["sourceIndex"] > r["sourceIndex"]),
                default=total,
            )
            if low <= c["start"] < c["end"] <= high:
                accepted.append(c)
                continue
            reason = "order"
        review.append({**r, "reason": reason})
    return sorted(accepted, key=lambda x: x["start"]), review


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("picture", "voice", "report", "cues", "out"):
        p.add_argument(name, type=Path)
    p.add_argument("--fps", type=float, required=True)
    p.add_argument("--frames", type=int, required=True)
    opt = p.parse_args()
    ok, review = recover(
        studio.read(opt.cues),
        studio.read(opt.report),
        opt.fps,
        opt.frames,
        features(opt.picture),
        features(opt.voice),
    )
    opt.out.mkdir()
    studio.dump(opt.out / "placed.json", ok)
    studio.dump(opt.out / "review.json", review)
    (opt.out / "placed.srt").write_text(
        "".join(
            f"{i}\n{studio.clock(r['start'], opt.fps)} --> {studio.clock(r['end'], opt.fps)}\n{r['text']}\n\n"
            for i, r in enumerate(ok, 1)
        )
    )
    print(len(ok), len(review))

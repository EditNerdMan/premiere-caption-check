"""Read-only, piecewise video vs dialogue alignment. Positive = later in WAV."""

import argparse
import itertools
import json

import numpy as np

HZ = 50
WINDOW = 12 * HZ
SEARCH = 50 * HZ


def energy(path):
    from studio import pcm

    samples = pcm(path, 8000)
    frames = samples[: len(samples) // 160 * 160].reshape(-1, 160)
    return np.log(1e-9 + np.mean(frames.astype(float) ** 2, axis=1))


def match(video, voice, start):
    z = np.asarray(video[start : start + WINDOW], float)
    lo = max(0, start - SEARCH)
    x = np.asarray(voice[lo : start + WINDOW + SEARCH], float)
    if (
        len(x) < len(z)
        or len(z) != WINDOW
        or not np.isfinite(x).all()
        or not np.isfinite(z).all()
        or z.std() < 0.18
    ):
        return None
    z = z - z.mean()

    def sums(a):
        c = np.cumsum(np.r_[0.0, a])
        return c[WINDOW:] - c[:-WINDOW]

    variance = np.maximum(0, sums(x * x) / WINDOW - (sums(x) / WINDOW) ** 2)
    score = np.correlate(x, z) / (
        WINDOW * np.std(z) * np.sqrt(np.maximum(variance, 1e-10))
    )
    score[variance < 0.18**2] = -1
    best = int(np.argmax(score))
    others = score[np.abs(np.arange(len(score)) - best) > HZ // 2]
    if not len(others) or score[best] < 0.58 or score[best] - others.max() < 0.12:
        return None
    return int(lo + best - start), round(float(score[best]), 3)


def analyze(video, voice):
    rows = []
    groups = []
    for start in range(0, len(video) - WINDOW + 1, WINDOW):
        row = {"start": start // HZ, "end": (start + WINDOW) // HZ, "status": "review"}
        rows.append(row)
        hit = match(video, voice, start)
        if hit is None:
            continue
        lag, score = hit
        row.update(offset_s=lag / HZ, score=score)
        if (
            not groups
            or groups[-1][-1]["end"] != row["start"]
            or abs(groups[-1][0]["offset_s"] - lag / HZ) > 0.081
        ):
            groups.append([])
        groups[-1].append(row)
    if len(video) % WINDOW:
        rows.append(
            {
                "start": len(video) // WINDOW * 12,
                "end": len(video) / HZ,
                "status": "review",
            }
        )
    spans = []
    for group in groups:
        if len(group) < 2:
            continue
        offset = float(np.median([r["offset_s"] for r in group]))
        span = {
            "start": group[0]["start"],
            "end": group[-1]["end"],
            "offset_s": round(offset, 3),
        }
        for r in group:
            r["status"] = "matched"
        spans.append(span)
    changes = [
        {
            "after": a["end"],
            "before": b["start"],
            "delta_s": round(b["offset_s"] - a["offset_s"], 3),
        }
        for a, b in itertools.pairwise(spans)
        if abs(a["offset_s"] - b["offset_s"]) > 0.12
    ]
    return {
        "sign": "voice_time = video_time + offset_s",
        "window_s": 12,
        "search_s": 50,
        "spans": spans,
        "changes": changes,
        "review": sum(r["status"] == "review" for r in rows),
        "windows": rows,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("video", "voice", "output"):
        p.add_argument(key)
    args = p.parse_args()
    report = analyze(energy(args.video), energy(args.voice))
    with open(args.output, "x", encoding="utf-8") as f:
        json.dump(report, f, indent=2, allow_nan=False)
    print(
        f"일치 구간 {len(report['spans'])}개 · 시간차 변화 {len(report['changes'])}곳 · 검토 필요 {report['review']}구간"
    )
    for change in report["changes"][:3]:
        m, s = divmod(change["after"], 60)
        n, t = divmod(change["before"], 60)
        print(f"{m}:{s:02d} ~ {n}:{t:02d}  {change['delta_s']:+.2f}s")


if __name__ == "__main__":
    main()

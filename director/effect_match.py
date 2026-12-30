"""Verify isolated effect files against local effect stems, without copying audio."""

from collections import defaultdict
from statistics import median

import numpy as np


def pattern(samples, rate):
    x = np.asarray(samples, dtype=float)
    if x.ndim != 1 or len(x) < rate * 0.09 or not np.isfinite(x).all():
        return None
    peak = np.max(np.abs(x))
    if peak < 0.0001:
        return None
    nz = np.flatnonzero(np.abs(x) > peak * 0.025)
    begin = int(nz[0])
    z = x[begin : min(int(nz[-1]) + 1, begin + rate)]
    if len(z) < rate * 0.08:
        return None
    z = z - z.mean()
    if np.linalg.norm(z) < 0.001:
        return None
    return begin, z


def scan(samples, stem, rate, threshold=0.72):
    from scipy.signal import fftconvolve, find_peaks

    item = pattern(samples, rate)
    if not item:
        return []
    start, z = item
    y = np.asarray(stem, dtype=float)
    n = len(z)
    if y.ndim != 1 or len(y) < n or not np.isfinite(y).all():
        return []
    dot = fftconvolve(y, z[::-1], mode="valid")

    def sums(a):
        c = np.cumsum(np.r_[0.0, a])
        return c[n:] - c[:-n]

    energy = np.maximum(sums(y * y) - sums(y) ** 2 / n, 0.0)
    zz = float(z @ z)
    rho = np.abs(dot) / np.sqrt(zz * np.maximum(energy, 1e-12))
    rho[energy / n < 1e-10] = 0
    pk = (
        find_peaks(
            np.r_[0, rho, 0], height=threshold, distance=max(1, int(0.22 * rate))
        )[0]
        - 1
    )
    return [
        {
            "at": float((i - start) / rate),
            "correlation": round(float(min(1, rho[i])), 5),
            "gain_db": round(float(20 * np.log10(abs(dot[i]) / zz)), 2),
            "peak_dbfs": round(float(20 * np.log10(np.max(np.abs(y[i : i + n])))), 2),
        }
        for i in pk
        if i >= start
    ]


def link(events, observations, window=0.4):
    candidates = []
    for i, q in enumerate(events):
        for j, hit in enumerate(observations):
            d = hit["at"] - q["at"]
            if q["asset"] == hit["asset"] and abs(d) <= window:
                candidates.append((abs(d), -hit["correlation"], i, j, d))
    assigned = set()
    used = set()
    pairs = []
    for _, _, i, j, d in sorted(candidates):
        if i in assigned or j in used:
            continue
        assigned.add(i)
        used.add(j)
        pairs.append(dict(observations[j], source_event=i, delta_ms=round(1000 * d, 1)))
    return pairs


def learn(pairs):
    bins = defaultdict(list)
    for row in pairs:
        bins[row["asset"]].append(row)
    return {
        k: {
            "n": len(items),
            "gain_db": median(r["gain_db"] for r in items),
            "peak_dbfs": median(r["peak_dbfs"] for r in items),
            "delta_ms": median(r["delta_ms"] for r in items),
            "play": False,
        }
        for k, items in bins.items()
        if len(items) >= 3
    }


def cue_profile(episodes):
    """Use verified onsets only. Nonmatches are unknown, not negative labels."""
    import project_memory as pm

    bins = defaultdict(list)
    for episode, (titles, observed) in episodes.items():
        hits = pm.pair(titles, observed)
        for i, hit in hits.items():
            title = titles[i]
            bins[pm.feature(title["text"])].append(
                (episode, hit, hit["at"] - title["at"])
            )
    profile = {}
    for key, rows in bins.items():
        chosen = max(
            sorted({r["asset"] for _, r, _ in rows}),
            key=lambda a: sum(r["asset"] == a for _, r, _ in rows),
        )
        group = [x for x in rows if x[1]["asset"] == chosen]
        profile[key] = {
            "total": len(rows),
            "support": len(group),
            "episodes": len({e for e, _, _ in group}),
            "asset": chosen,
            "offset": median(d for _, _, d in group),
            "gain_db": median(r["gain_db"] for _, r, _ in group),
        }
    return profile


def audition(notes, evidence, profile, spacing=3):
    import project_memory as pm

    if len(notes) != len(evidence):
        raise ValueError("mismatched evidence")
    previous = -float("inf")
    results = []
    for note, ev in zip(notes, evidence):
        t, _, _, text = note["cue"][:4]
        if t != ev["at"]:
            raise ValueError("time mismatch")
        q = profile.get(pm.feature(text))
        reasons = list(ev["hold"])
        if (
            not q
            or q["support"] < 3
            or q["episodes"] < 2
            or q["support"] * 2 < q["total"]
        ):
            reasons.append("no repeatable waveform")
        if q and (q["offset"] < 0 or t + q["offset"] >= note["cue"][1]):
            reasons.append("outside cue")
        if q and t + q["offset"] - previous < spacing:
            reasons.append("spacing")
        if not reasons:
            previous = t + q["offset"]
        results.append(
            {"at": t, "hold": reasons, "choice": None if reasons else q, "play": False}
        )
    return results

"""Learn held and placed effects from project decisions. Listening suggestions only."""

import re
from collections import Counter, defaultdict
from statistics import median

import editor_memory as em
import project_memory as pm


def keys(program, text, role):
    feature = pm.feature(text)
    return [
        (program, role, feature),
        (program, role),
        ("*", role, feature),
        ("*", feature),
    ]


def examples(program, rows, sounds):
    # Absence of a matched event is only a proxy. Ignore ambiguous near misses.
    links = pm.pair(rows, sounds)
    for i, (r, role) in enumerate(zip(rows, pm.roles(rows), strict=True)):
        q = links.get(i)
        if not q and any(abs(s["at"] - r["at"]) < 1 for s in sounds):
            continue
        yield {
            "program": program,
            "text": r["text"],
            "role": role,
            "at": r["at"],
            "effect": q,
        }


def fit(groups):
    bins = defaultdict(list)
    for episode, items in groups.items():
        for r in items:
            q = r["effect"]
            value = (
                (em.family(q["asset"]), q["at"] - r["at"], pm.level(q)) if q else None
            )
            for k in keys(r["program"], r["text"], r["role"]):
                bins["/".join(k)].append((episode, value))
    model = {}
    for k, items in bins.items():
        n = len(items)
        hits = [s for _, s in items if s]
        tag, count = (
            Counter(s[0] for s in hits).most_common(1)[0] if hits else ("unknown", 0)
        )
        levels = [s[2] for s in hits if s[0] == tag and s[2] is not None]
        offsets = [s[1] for s in hits]
        model[k] = {
            "n": n,
            "hits": len(hits),
            "support": len({e for e, _ in items}),
            "positive_groups": len({e for e, h in items if h}),
            "rate": (len(hits) + 1) / (n + 5),
            "family": tag if count >= 3 and count * 2 >= len(hits) else "unknown",
            "offset": median(offsets) if offsets else 0,
            "raw_volume": median(levels)
            if len(levels) >= 3 and tag != "unknown" and count * 2 >= len(hits)
            else None,
        }
    return model


def decide(model, program, text, role, at, mixed, speech=False):
    for key in keys(program, text, role):
        g = model.get("/".join(key))
        if g and g["support"] >= 2 and g["n"] >= 10:
            break
    else:
        g = None
    reasons = []
    # Separate borderline suggestions from the high-confidence listening queue.
    if not g or g["positive_groups"] < 2 or g["rate"] < 0.15:
        reasons.append("low support")
    elif g["rate"] < 0.20:
        reasons.append("borderline evidence")
    if re.search(r"사망|부상|재난|사고|희생|장례", text):
        reasons.append("sensitive")
    if role == "dialogue-like" or speech:
        reasons.append("speech")
    if mixed:
        reasons.append("mixed")
    return {
        "at": max(0, at + (g["offset"] if g else 0)),
        "evidence": g,
        "hold": reasons,
        "listen": not reasons,
        "play": False,
    }


def audit(groups):
    """Measure by held-out project, never random graphics from the same project."""
    counts = Counter(tp=0, fp=0, tn=0, fn=0)
    for k, items in groups.items():
        model = fit({j: rows for j, rows in groups.items() if j != k})
        for r in items:
            d = decide(model, r["program"], r["text"], r["role"], r["at"], False)
            truth = bool(r["effect"])
            counts[
                ("t" if d["listen"] == truth else "f") + ("p" if d["listen"] else "n")
            ] += 1
    return dict(counts)

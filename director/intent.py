"""Local edit decisions. No master media or reference text at inference."""

import re
from collections import Counter, defaultdict
from statistics import median

import beats
import personal


def annotate(rows, env, cuts):
    for r in rows:
        r["beat"] = beats.features(env, r["start"], cuts)[0]


def fit(sets):
    groups = defaultdict(list)
    for ep in sets:
        for r in ep:
            for k in [r["beat"], r["group"] + "|" + r["beat"], r["shape"]]:
                groups[k].append(r)
    result = {}
    for k, rows in groups.items():
        if len(rows) < 12:
            continue
        hits = [r for r in rows if r["band"]]
        result[k] = {
            "n": len(rows),
            "styles": dict(Counter(str(r["design"]) for r in rows)),
            "rate": (len(hits) + 2) / (len(rows) + 4),
            "offset": median([r["lead"] for r in hits] or [0]),
            "band": Counter(r["band"] for r in hits).most_common(1)[0][0]
            if hits
            else "mid",
            "context": sum(r["situation"] for r in rows) / len(rows),
        }
    return result


def feedback(before, after):
    if not before or len(before) != len(after):
        raise ValueError("Use paired original and approved CSV")
    votes = defaultdict(Counter)
    for a, b in zip(before, after):
        if any(a[k] != b[k] for k in ("start", "end")):
            raise ValueError("Cue times changed")
        key = personal.bucket(a["text"])
        for k, allowed in [
            ("design", list("12345")),
            ("sound", ["low", "mid", "high", "off", "auto"]),
        ]:
            if str(b[k]) not in allowed:
                raise ValueError("Invalid edit")
            if a[k] != b[k]:
                votes[key + "/" + k][str(b[k])] += 1
    return {key: dict(v) for key, v in votes.items()}


def winner(votes, key):
    v = Counter(votes.get(key, {}))
    if v:
        value, count = v.most_common(1)[0]
        if count >= 2 and count > sum(v.values()) / 2:
            return value


def propose(text, role):
    clean = re.sub(r"[^가-힣0-9 ]", "", text).strip()
    if not clean:
        return ""
    if role == "question":
        return clean[:14].rstrip() + "?"
    if role == "turn":
        return "그런데…"
    if role == "reaction":
        return "(" + clean[:10].rstrip() + "!)"
    return "(" + " ".join(clean.split()[-3:])[:14].rstrip() + ")"


def plan(rows, p, samples, env, cuts, fps, ideas, override=False):
    model = p["director"]
    stats = p.get("intent", {})
    votes = p.get("feedback", {})
    suggestions = {r["start"]: r for r in ideas}
    last = -10
    log = []
    for i, r in enumerate(rows):
        t = r["start"] / fps
        beat, cut = beats.features(env, t, cuts)
        nearby = [s for s in samples if abs(s["t"] - t) <= 0.65]
        mouth = max([s.get("mouth", 0) for s in nearby] + [0])
        pets = any(s.get("animals") for s in nearby)
        text = r["text"]
        key = personal.bucket(text)
        learned = personal.select(model, r)
        g = stats.get(key + "|" + beat, stats.get(beat, {}))
        role = key
        if role in ("talk", "short"):
            if i and rows[i - 1]["kind"] == "question":
                role = "answer"
            elif len(text) <= 12 and (
                mouth > 0.085 or re.search("ㅋㅋ|하하|웃음|와아", text)
            ):
                role = "reaction"
            elif cut is not None and len(text) <= 16:
                role = "cut"
        style = learned["design"]
        if g.get("styles"):
            style = int(max(g["styles"], key=g["styles"].get))
        style = {
            "reaction": 5,
            "turn": 4,
            "question": 2,
            "answer": 1,
            "focus": 4,
            "cut": 2,
        }.get(role, style)
        if not override:
            r["design"] = int(winner(votes, key + "/design") or style)
        tendency = g.get("context", learned["situation"])
        pattern = model.get("situation") or learned
        if (
            (
                role in ("reaction", "turn", "question", "answer", "cut", "focus")
                or (tendency > 0.45 and len(text) <= 12)
            )
            and t - last > max(3, pattern["duration"] * 1.6)
            and not re.search("[a-zA-Z]", text)
        ):
            phrase = propose(text, role)
            if phrase:
                if pattern["bracket"] > 0.25 and not phrase.startswith("("):
                    phrase = "(" + phrase + ")"
                suggestions[r["start"]] = {
                    "start": r["start"],
                    "end": r["end"],
                    "reason": role,
                    "quote": text,
                    "before": rows[i - 1]["text"] if i else "",
                    "after": rows[i + 1]["text"] if i + 1 < len(rows) else "",
                    "suggestion": phrase,
                    "lengthGuide": pattern["length"],
                    "durationGuide": pattern["duration"],
                }
                last = t
        rate = g.get("rate", learned["hitRate"])
        score = (
            0.55 * rate
            + 0.25 * learned["hitRate"]
            + 0.12 * (cut is not None)
            + 0.15 * (role in ("reaction", "turn", "focus", "answer"))
            + 0.06 * beat.endswith("attack")
        )
        at = max(
            0,
            min(
                len(env) / 20 - 0.08,
                (cut if cut is not None else t) + g.get("offset", learned["offset"]),
            ),
        )
        choice = winner(votes, key + "/sound")
        if choice == "auto":
            choice = None
        log.append(
            {
                "frame": r["start"],
                "role": role,
                "beat": beat,
                "mouth": round(mouth, 3),
                "pet": bool(pets),
                "style": r.get("design"),
                "score": round(score, 4),
                "at": round(at, 4),
                "band": choice or g.get("band", learned["band"]),
                "peak": learned["peak"],
                "manual": bool(choice),
                "examples": g.get("n", 0),
            }
        )
    kept = []
    for a in sorted(log, key=lambda a: (a["manual"], a["score"]), reverse=True):
        if a["band"] in ("off", "auto") or (not a["manual"] and a["score"] < 0.48):
            continue
        if all(abs(a["at"] - x["at"]) >= max(2.5, p["gap"] * 0.65) for x in kept):
            kept.append(a)
    ideas[:] = sorted(suggestions.values(), key=lambda a: a["start"])
    for a in log:
        a["selected"] = a in kept
    return log


def soundfile(folder, band, role, previous):
    if not folder or not (folder / "pool.json").is_file():
        return None
    import json

    pool = json.loads((folder / "pool.json").read_text())
    target = {"low": 320, "mid": 1500, "high": 4200}[band]
    ms = 220 if role in ("reaction", "question") else 480

    def score(a):
        return (
            abs(a["hz"] - target) / target
            + abs(a["ms"] - ms) / 450
            + (0.45 if a["id"] in previous else 0)
        )

    if not pool:
        return None
    item = min(pool, key=score)
    previous.append(item["id"])
    del previous[:-3]
    return folder / f"hit-{int(item['id']):03d}.wav"

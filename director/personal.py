"""Apply a frozen personal profile. No reference inputs are used during inference."""

import re


def bucket(text):
    if re.match(r"^(아니|어머|와[ !,.]|헐|정말|진짜|앗|뭐야|오[ !,.]|하하)", text):
        return "reaction"
    if re.match(r"^(그런데|근데|하지만|오히려|반대로)", text):
        return "turn"
    from studio import classify

    kind = classify(text)
    return "short" if kind == "talk" and len(text) <= 9 else kind


def shape(text):
    if re.match(r"^[(（【\[]", text.strip()):
        return "aside"
    return bucket(text) + (
        "/compact" if len(text) <= 6 else "/regular" if len(text) <= 15 else "/long"
    )


def select(model, row):
    group = model["groups"].get(bucket(row["text"]), model["all"])
    return model.get("shapes", {}).get(shape(row["text"]), group)


def apply(rows, p, ideas, override=False):
    model = p.get("director")
    if not model:
        return []
    bytime = {i["start"]: i for i in ideas}
    log = []
    for index, row in enumerate(rows):
        learned = select(model, row)
        key = bucket(row["text"])
        if not override:
            row["design"] = learned["design"]
            if key in ("turn", "reaction") and model.get("situation"):
                row["design"] = model["situation"]["design"]
        suggestion = bytime.get(row["start"])
        if (
            not suggestion
            and learned["situation"] >= 0.48
            and key in ("short", "reaction", "focus")
            and len(row["text"]) <= 15
        ):
            suggestion = {
                "start": row["start"],
                "end": row["end"],
                "reason": "short reaction",
                "quote": row["text"],
                "suggestion": row["text"].strip(".!"),
            }
            ideas.append(suggestion)
        if suggestion:
            suggestion.setdefault("before", rows[index - 1]["text"] if index else "")
            suggestion.setdefault(
                "after", rows[index + 1]["text"] if index + 1 < len(rows) else ""
            )
            suggestion["designGuide"] = (
                model["situation"]["design"]
                if model.get("situation")
                else learned["design"]
            )
            shape = model.get("situation") or learned
            phrase = suggestion["suggestion"]
            if shape["bracket"] >= 0.15 and not phrase.startswith("("):
                suggestion["suggestion"] = "(" + phrase + ")"
            suggestion["lengthGuide"] = shape["length"]
            suggestion["durationGuide"] = shape["duration"]
        font = tune(p, row).get("font")
        log.append(
            {
                "font": font or "system",
                "substitution": font != learned.get("font"),
                "frame": row["start"],
                "category": key,
                "examples": learned["count"],
                "situationRate": learned["situation"],
                "fxRate": learned["hitRate"],
            }
        )
    ideas.sort(key=lambda r: r["start"])
    return log


def tune(p, row):
    if not p.get("director"):
        return p
    stat = select(p["director"], row)
    from localfonts import installed

    name = next((n for n in stat.get("fonts", []) if n in installed()), None)
    return {
        **p,
        "font": name,
        "y": stat["y"],
        "x": stat["x"],
        "colors": [stat["color"]] if stat["color"] else p["colors"],
        "heights": dict.fromkeys(("lower", "display"), stat["height"]),
    }


def effects(rows, p, fps):
    model = p["director"]
    last = -100
    credit = {}
    result = {}
    for r in rows:
        if r.get("sound", "auto") != "auto":
            continue
        stat = select(model, r)
        key = bucket(r["text"])
        credit[key] = credit.get(key, 0) + stat["hitRate"]
        at = max(0, r["start"] / fps + stat["offset"])
        if credit[key] >= 0.5 and at - last >= max(2.0, p["gap"] * 0.45):
            result[r["start"]] = (at, stat["band"], stat["peak"])
            credit[key] -= 1
            last = at
    return result

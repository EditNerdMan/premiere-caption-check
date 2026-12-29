"""Paired broadcast learning. Public profiles contain statistics, never dialogue."""

import argparse
import json
import os
import re
import unicodedata
from collections import Counter
from pathlib import Path
from statistics import mean, median

import paired
import sequence
import stems
from personal import bucket, shape
from studio import dump, read


def measure(project, visual, audio):
    if (
        max(abs(x - project["duration"]) for x in (audio["length"], visual["duration"]))
        > 0.08
    ):
        raise ValueError("Timeline length mismatch")
    samples = visual["samples"]
    hits = audio["hits"]
    observations = []
    for a, b, track, text, fonts in sorted(project["graphics"]):
        if b - a < 0.2 or b - a > 20:
            continue
        candidates = [
            s
            for s in samples
            if a + 0.05 <= s["t"] <= b - 0.05
            and s["state"] == "layer"
            and 0.014 < s["h"] < 0.31
            and 0.035 < s["w"] < 0.93
        ]
        if not candidates:
            continue
        y = median(s["y"] for s in candidates)
        match = min(
            candidates,
            key=lambda s: abs(y - s["y"]) + 0.035 * abs(s["t"] - (a + b) / 2),
        )
        speech = audio["voice"][round(a * 50) : round(b * 50)]
        if not speech:
            continue
        in_brackets = bool(re.search(r"[(（【\[][^)）】\]]+[)）】\]]", text))
        situation = in_brackets or (
            len(text) <= 16 and (mean(speech) < 0.35 or y < 0.65)
        )
        band = None
        nearby = [h for h in hits if -0.16 <= h["t"] - a <= 0.34]
        event = min(nearby, key=lambda h: abs(h["t"] - a)) if nearby else None
        if event:
            band = event["band"]
        design = (
            2
            if match["light"] > 0.48
            else 1
            if match["dark"] > 0.42
            else 5
            if in_brackets
            else 4
            if match["color"] and y < 0.7
            else 3
        )
        observations.append(
            {
                "start": a,
                "seconds": b - a,
                "track": track,
                "font": next(iter(fonts), None),
                "group": bucket(text),
                "shape": shape(text),
                "situation": situation,
                "bracket": in_brackets,
                "length": len(text),
                "design": design,
                "x": match["x"],
                "y": match["y"],
                "h": match["h"],
                "color": match["color"],
                "band": band,
                "lead": round(event["t"] - a, 3) if event else None,
                "peak": event["peak"] if event else None,
            }
        )
    if len(observations) < 10:
        raise ValueError("Insufficient matched graphics")
    return observations


def common(items, default):
    counts = Counter(x for x in items if x is not None)
    return counts.most_common(1)[0][0] if counts else default


def summary(rows):
    fx = [r for r in rows if r["band"]]

    def med(k, group=rows, default=0):
        return round(median(r[k] for r in group), 4) if group else default

    return {
        "count": len(rows),
        "font": common((r["font"] for r in rows), None),
        "fonts": [
            f for f, _ in Counter(r["font"] for r in rows if r["font"]).most_common(6)
        ],
        "design": common((r["design"] for r in rows), 1),
        "x": med("x"),
        "y": med("y"),
        "height": med("h"),
        "duration": med("seconds"),
        "situation": round(mean(r["situation"] for r in rows), 4),
        "bracket": round(mean(r["bracket"] for r in rows), 4),
        "length": med("length"),
        "color": common((r["color"] for r in rows), None),
        "hitRate": round(len(fx) / len(rows), 4),
        "hits": len(fx),
        "band": common((r["band"] for r in fx), "mid"),
        "offset": med("lead", fx),
        "peak": med("peak", fx, -26),
    }


def fit(episodes):
    rows = [r for episode in episodes for r in episode]
    allstats = summary(rows)
    groups = {}
    for k in sorted({r["group"] for r in rows}):
        sample = [r for r in rows if r["group"] == k]
        if len(sample) >= 8:
            groups[k] = summary(sample)
    shapes = {}
    for k in sorted({r["shape"] for r in rows}):
        subset = [r for r in rows if r["shape"] == k]
        if len(subset) >= 16:
            shapes[k] = summary(subset)
    examples = [r for r in rows if r["situation"]]
    colors = Counter(r["color"] for r in rows if r["color"])
    return {
        "version": 2,
        "colors": [k for k, _ in colors.most_common(6)],
        "pages": [],
        "layout": [],
        "heights": {
            "display": groups.get("focus", allstats)["height"],
            "lower": groups.get("talk", allstats)["height"],
        },
        "y": allstats["y"],
        "matched": allstats["hits"],
        "gap": max(
            3,
            min(
                10,
                round(
                    sum(max(r["start"] for r in e) for e in episodes)
                    / max(1, allstats["hits"]),
                    2,
                ),
            ),
        ),
        "band": allstats["band"],
        "director": {
            "episodes": len(episodes),
            "all": allstats,
            "groups": groups,
            "shapes": shapes,
            "situation": summary(examples) if examples else None,
        },
    }


def validate(profile, test):
    model = profile["director"]

    def scores(regional):
        errors = []
        design = []
        brier = []
        context = []
        for r in test:
            g = (
                model["shapes"].get(
                    r["shape"], model["groups"].get(r["group"], model["all"])
                )
                if regional
                else model["all"]
            )
            errors.append(abs(g["y"] - r["y"]))
            design.append(g["design"] == r["design"])
            brier.append((g["hitRate"] - bool(r["band"])) ** 2)
            context.append((g["situation"] - r["situation"]) ** 2)
        return {
            k: round(mean(v), 5)
            for k, v in [
                ("yMAE", errors),
                ("styleAgreement", design),
                ("fxBrier", brier),
                ("contextBrier", context),
            ]
        }

    return {"count": len(test), "global": scores(False), "contextual": scores(True)}


def evaluate(sets, out, show=None, examples=()):
    if len(sets) < 2:
        raise ValueError("Training and independent episode required")
    prof = fit(sets[:-1])
    if all("beat" in r for e in sets[:-1] for r in e):
        import intent

        prof["intent"] = intent.fit(sets[:-1])
    if show:
        import production

        prof = production.train(sets[:-1], show, examples)
    report = validate(prof, sets[-1])
    dump(out / "profile.json", prof)
    dump(out / "holdout.json", report)
    return report


def train(config, out):
    if len(config) < 2:
        raise ValueError("Use at least two episodes")
    for key in ("clean", "master", "effect", "speech"):
        if len(
            {(Path(r[key]).stat().st_dev, Path(r[key]).stat().st_ino) for r in config}
        ) != len(config):
            raise ValueError("Repeated source")
    names = [unicodedata.normalize("NFC", r["sequence"]) for r in config]
    if len(set(names)) != len(names):
        raise ValueError("Repeated sequence")
    out.mkdir(mode=0o700)
    projects = {}
    for path in {r["project"] for r in config}:
        projects.update(
            sequence.extract(
                path, [n for n, r in zip(names, config) if r["project"] == path]
            )
        )
    sets = []
    for i, (r, n) in enumerate(zip(config, names)):
        scan = (
            paired.scan_cues(r["clean"], r["master"], projects[n])
            if r.get("sampling") == "cue"
            else paired.scan(r["clean"], r["master"])
        )
        audio = stems.measure(r["effect"], r["speech"], scan["duration"])
        data = measure(projects[n], scan, audio)
        if i < len(config) - 1:
            import beats
            import intent

            intent.annotate(data, beats.envelope(r["speech"]), beats.cuts(r["clean"]))
        dump(out / f"measurements-{i + 1}.json", data)
        sets.append(data)
    return evaluate(
        sets,
        out,
        config[0].get("show"),
        [g[3] for name in names[:-1] for g in projects[name]["graphics"]],
    )


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(train(read(args.manifest), args.output), indent=2))

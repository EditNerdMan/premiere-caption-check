"""Local Premiere timeline observations. No edits, uploads or asset copying."""

import hashlib
import json
import math
import os
import re
import statistics
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path


def number(value):
    try:
        v = float(value)
        if math.isfinite(v):
            return v
    except (TypeError, ValueError):
        pass
    return None


def components(x, ref):
    chain = ref(x.find(".//Components"))
    if chain is None:
        return
    for el in chain.findall("./ComponentChain/Components/Component"):
        component = ref(el)
        if component is not None:
            yield component


def audio_kind(name, tag):
    if re.search(
        r"(?i)(?:^|[ _.-])(?:MIX|SOV|EFX|STEM|M&E)(?:[ _.-]|$)|효과음\s*전체", name
    ):
        return "stem"
    if Path(name).suffix.lower() not in {
        ".wav",
        ".aif",
        ".aiff",
        ".mp3",
        ".aac",
        ".flac",
        ".m4a",
        ".caf",
    } or re.match(r"(?i)^(DJI_|[A-Z]\d{3}C\d{3})", name):
        return None
    if tag.lower() in ("music", "dialogue", "ambience") or re.search(
        r"(?i)BGM|배경음악|음악|현장음|내레이션", name
    ):
        return None
    if tag.lower() == "sfx":
        return "sfx-tag"
    if re.search(
        r"(?i)sfx|효과음|효과_음|(?:^|[ _.-])fx[ _.-]|whoosh|swoosh|띠링|띵|뿅|휘익|글리치|타자소리|impact|pop sound",
        name,
    ):
        return "name"
    return None


def param(p):
    raw = p.findtext("StartKeyframe", "").split(",")
    frames = []
    for segment in p.findtext("Keyframes", "").split(";"):
        fields = segment.split(",")
        if (
            len(fields) >= 2
            and fields[0].lstrip("-").isdigit()
            and number(fields[1]) is not None
        ):
            frames.append([int(fields[0]), float(fields[1])])
    return {
        "name": p.findtext("Name"),
        "units": p.findtext("UnitsString"),
        "current": number(p.findtext("CurrentValue")),
        "start": number(raw[1]) if len(raw) > 1 else None,
        "variable": p.findtext("IsTimeVarying") == "true",
        "keys": frames,
    }


def observe(data, x, ref, video, track, start, end, parts):
    sub = ref(x.find("ClipTrackItem/SubClip"))
    if sub is None:
        return
    name = unicodedata.normalize("NFC", sub.findtext("Name", ""))
    clip = ref(sub.find("Clip"))
    pin = clip.findtext(".//InPoint") if clip is not None else None
    row = {
        "at": start,
        "end": end,
        "track": track,
        "id": x.get("ObjectID"),
        "in_ticks": int(pin) if pin and pin.lstrip("-").isdigit() else None,
    }
    if video:
        if not parts:
            if name in ("그래픽", "Graphic", "Graphics"):
                data["unreadable"] += 1
            return
        fonts = sorted(
            {
                font
                for _, names in parts
                for font in names
                if font
                not in {"AnimationType", "TextDocument", "TextStyle", "SourceText"}
                and re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{5,60}", font)
            }
        )
        motion = []
        for comp in components(x, ref):
            if comp.findtext("MatchName") != "AE.ADBE Text":
                continue
            p = ref(comp.find(".//Params/Param"))
            if p is not None:
                motion.append(p.findtext("IsTimeVarying") == "true")
        row.update(
            text=" ".join(t for t, _ in parts),
            fonts=fonts,
            animated=any(motion),
            layers=len(parts),
        )
        data["titles"].append(row)
        return
    kind = audio_kind(name, x.findtext(".//ESP.Tag", ""))
    if kind is None:
        return
    levels = []
    for comp in components(x, ref):
        fx = comp.findtext("FilterMatchName", "")
        if "volume" not in fx.lower():
            continue
        for el in comp.findall(".//Params/Param"):
            p = ref(el)
            if (
                p is not None
                and p.findtext("UnitsString") == "dB"
                and p.findtext("Name")
            ):
                levels.append(dict(param(p), component=fx))
    row.update(
        asset=Path(name).name,
        kind=kind,
        levels=levels,
        gain=number(clip.findtext("Gain")) if clip is not None else None,
    )
    data["stems" if kind == "stem" else "sounds"].append(row)


def level(sound):
    for p in sound.get("levels", []):
        if (
            p["component"].startswith("Internal Volume")
            and not p["variable"]
            and not p["keys"]
        ):
            return p["current"] if p["current"] is not None else p["start"]
    return None


def feature(text):
    text = text.strip()
    if text.startswith(("[", "(", "（", "〈")):
        return "aside"
    if "?" in text or "？" in text:
        return "question"
    if re.search("!|！|ㅋㅋ|ㅎㅎ|헉|대박", text):
        return "reaction"
    if re.search(r"\d", text):
        return "number"
    if len(text) <= 5:
        return "short"
    if len(text) <= 16:
        return "phrase"
    return "sentence"


def typeface(row):
    return next(
        (
            f
            for f in row["fonts"]
            if f not in ("AnimationType", "SourceText", "TextDocument", "TextStyle")
        ),
        "",
    )


def prepare(data):
    rows = []
    seen = set()
    for title in sorted(data["titles"], key=lambda r: r["at"]):
        key = (
            round(title["at"], 3),
            round(title["end"], 3),
            " ".join(title["text"].split()),
        )
        if key in seen or not key[2]:
            continue
        seen.add(key)
        rows.append(title)
    sounds = []
    for sound in data["sounds"]:
        if (
            audio_kind(sound["asset"], "sfx" if sound["kind"] == "sfx-tag" else "")
            in ("name", "sfx-tag")
            and 0 < sound["end"] - sound["at"] <= 12
        ):
            sounds.append(sound)
    return rows, sorted(sounds, key=lambda r: r["at"])


def roles(rows):
    counts = Counter(typeface(r) for r in rows if typeface(r))
    typical = counts.most_common(1)[0][0] if counts else ""
    repeated = Counter(r["text"].strip() for r in rows)
    for r in rows:
        text = r["text"].strip()
        if repeated[text] >= 4:
            role = "recurring"
        elif feature(text) == "aside":
            role = "aside"
        elif typeface(r) == typical and counts[typical] > 0.45 * len(rows):
            role = "dialogue-like"
        elif len(text) <= 32 and 0.32 <= r["end"] - r["at"] <= 9:
            role = "situation-candidate"
        else:
            role = "other"
        yield role


def pair(rows, sounds, window=0.45):
    edges = []
    for i, r in enumerate(rows):
        for j, q in enumerate(sounds):
            d = abs(q["at"] - r["at"])
            if d <= window:
                edges.append((d, i, j))
    result = {}
    used = set()
    for _, i, j in sorted(edges):
        if i not in result and j not in used:
            result[i] = sounds[j]
            used.add(j)
    return result


def keys(r):
    f = typeface(r)
    tag = feature(r["text"])
    return ["design/" + f + "/" + tag, "font/" + f, "text/" + tag, "all"]


def train(episodes):
    groups = defaultdict(list)
    seen = set()
    assets = defaultdict(list)
    for episode in episodes:
        rows, sounds = prepare(episode)
        if not rows:
            continue
        fingerprint = hashlib.sha256(
            json.dumps([(r["at"], r["text"]) for r in rows]).encode()
        ).hexdigest()
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        for q in sounds:
            assets[q["asset"]].append(q)
        linked = pair(rows, sounds)
        for i, (r, role) in enumerate(zip(rows, roles(rows), strict=True)):
            for k in keys(r) + ["role/" + role]:
                groups[k].append((r, linked.get(i), fingerprint))
    stats = {}
    for key, g in groups.items():

        def common(values):
            top = Counter(v for v in values if v).most_common(1)
            return top[0][0] if top else None

        hits = [(r, q) for r, q, _ in g if q]
        asset = common(q["asset"] for r, q in hits)
        same = [(r, q) for r, q in hits if q["asset"] == asset]
        raw = [level(q) for r, q in same if level(q) is not None]
        stats[key] = {
            "n": len(g),
            "episodes": len({k for r, q, k in g}),
            "matched": len(hits),
            "font": common(typeface(r) for r, q, k in g),
            "track": common(r["track"] for r, q, k in g),
            "duration": round(
                statistics.median(r["end"] - r["at"] for r, q, k in g), 3
            ),
            "chars": round(statistics.median(len(r["text"].strip()) for r, q, k in g)),
            "asset": asset,
            "examples": list(dict.fromkeys(r["text"] for r, q, k in g))[:3],
            "asset_episodes": len({k for r, q, k in g if q and q["asset"] == asset}),
            "support": len(same),
            "delay": round(statistics.median(q["at"] - r["at"] for r, q in same), 4)
            if same
            else None,
            "static_raw": statistics.median(raw) if len(raw) >= 2 else None,
        }
    if not stats:
        raise ValueError("No native graphics")
    catalog = {}
    for name, items in assets.items():
        raw = [level(q) for q in items if level(q) is not None]
        catalog[name] = {
            "n": len(items),
            "track": Counter(q["track"] for q in items).most_common(1)[0][0],
            "duration": statistics.median(q["end"] - q["at"] for q in items),
            "static_raw": statistics.median(raw) if raw else None,
            "static_n": len(raw),
        }
    return {"projects": len(seen), "groups": stats, "assets": catalog}


def recommend(model, text, font="", mixed=True):
    table = model["groups"]
    shape = table.get("text/" + feature(text), table["all"])
    style = shape if shape["episodes"] >= 2 and shape["n"] >= 6 else table["all"]
    sound = None
    if not mixed:
        for k in keys({"text": text, "fonts": [font]})[:-1]:
            p = table.get(k)
            if not p or p["episodes"] < 2 or p["n"] < 5:
                continue
            if (
                p["matched"] / p["n"] >= 0.22
                and p["support"] >= 3
                and p["asset_episodes"] >= 2
            ):
                sound = {k: p[k] for k in ("asset", "delay", "static_raw", "support")}
            break
    return {
        "font": style["font"],
        "track": style["track"],
        "duration": style["duration"],
        "sound": sound,
        "reviewOnly": True,
    }


def predict(model, rows):
    out = []
    for r in rows:
        suggestion = recommend(model, r["text"], typeface(r), False)["sound"]
        if not suggestion:
            continue
        at = r["at"] + suggestion["delay"]
        if at < 0 or any(abs(q["at"] - at) < 0.35 for q in out):
            continue
        out.append({"at": at, **suggestion})
    return out


def main():
    import argparse

    import sequence
    import show_pass

    os.umask(0o077)
    parser = argparse.ArgumentParser(
        description="Private timeline archive. Use one approved sequence per episode."
    )
    sub = parser.add_subparsers(dest="action", required=True)
    read = sub.add_parser("extract")
    read.add_argument("project", type=Path)
    read.add_argument("sequence")
    read.add_argument("output", type=Path)
    fit = sub.add_parser("learn")
    fit.add_argument("theme", choices=list(show_pass.THEMES))
    fit.add_argument("output", type=Path)
    fit.add_argument("observations", type=Path, nargs="+")
    fit.add_argument("--rgb", nargs=2, type=Path, metavar=("CLEAN", "MASTER"))
    args = parser.parse_args()
    if args.action == "extract":
        digest = hashlib.sha256(args.project.read_bytes()).hexdigest()
        result = sequence.extract(args.project, [args.sequence], decisions=True)[
            args.sequence
        ]
        if digest != hashlib.sha256(args.project.read_bytes()).hexdigest():
            raise ValueError("Project changed during read")
        result.update(sequence=args.sequence, source_digest=digest)
    else:
        import finishing_memory as fm

        observations = []
        unique = set()
        for p in args.observations:
            episode = json.loads(p.read_text(encoding="utf8"))
            rows, _ = prepare(episode)
            fingerprint = tuple((r["at"], r["text"]) for r in rows)
            if fingerprint not in unique:
                observations.append(episode)
                unique.add(fingerprint)
        model = train(observations)
        result = {
            "name": args.theme,
            "design": show_pass.THEMES[args.theme],
            "votes": {},
            "archive": model,
            "habits": fm.profile(observations),
        }
        if args.rgb:
            import numpy as np

            result["treatment"] = fm.measure(
                *(np.load(p, mmap_mode="r", allow_pickle=False) for p in args.rgb)
            )
    with args.output.open("x", encoding="utf8") as f:
        json.dump(result, f, ensure_ascii=False, allow_nan=False)


if __name__ == "__main__":
    main()


def advise(plan, duration):
    """Keep private examples and filenames out of the render manifest."""
    model = plan["design"].pop("archive", None)
    if not model:
        return []
    advice = []
    reserved = []
    for note in plan["notes"]:
        at, _, _, text, *_ = note["cue"]
        choice = recommend(model, text, mixed=plan["mixed"])
        q = choice["sound"]
        if q:
            when = at + q["delay"]
            if (
                not 0 <= when < duration
                or any(
                    a <= when + 0.32 and b >= when - 0.08
                    for a, b in plan.get("silence", [])
                )
                or any(abs(t - when) < 0.35 for t in reserved)
            ):
                choice["sound"] = None
            else:
                q["at"] = when
                reserved.append(when)
        advice.append(dict(choice, at=at, text=text))
    return advice

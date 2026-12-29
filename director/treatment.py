"""Editable local design proofs and pause-aware effect review."""

import re
from collections import Counter, defaultdict
from statistics import median
from xml.sax.saxutils import escape


def learn(episodes):
    groups = defaultdict(list)
    for episode in episodes:
        for r in episode:
            if r.get("track") is not None and r.get("h") and r.get("y"):
                groups[str(r["design"])].append(r)
    return {
        k: {
            "track": Counter(r["track"] for r in rows).most_common(1)[0][0],
            "height": median(r["h"] for r in rows),
            "y": median(r["y"] for r in rows),
            "samples": len(rows),
        }
        for k, rows in groups.items()
        if len(rows) >= 5
    }


def recipe(p, design, speaker):
    layer = p.get("geometry", {}).get(str(design), {})
    g = p.get("bankStyle", {}).get("groups", {}).get("lower", {})
    palette = [
        c for c in g.get("palette", []) if re.fullmatch("#[a-fA-F0-9]{6}", c)
    ] or ["#62d6c3"]
    code = sum(map(ord, speaker)) if speaker else 0
    return {
        "accent": palette[(code + int(design) - 1) % len(palette)],
        "height": max(82, min(152, round(1080 * layer.get("height", 0.1)))),
        "y": max(215, min(910, round(1080 * layer.get("y", 0.82)))),
        "track": layer.get("track"),
        "samples": layer.get("samples", 0),
    }


def proof(r, style, speaker):
    h, y, c = style["height"], style["y"], style["accent"]
    text = r["text"].strip()
    size = min(int(h * 0.54), int(1440 / max(1, len(text))))
    if size < 30:
        return None
    label = ""
    if speaker and len(speaker) <= 12:
        label = f'<g id="speaker"><rect x="176" y="-54" width="444" height="54" fill="{c}"/><text x="198" y="-15" font-size="32" fill="#080911">{escape(speaker)}</text></g>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" width="1920" height="1080"><g transform="translate(0 {y - h // 2})" font-family="sans-serif" font-weight="bold"><rect id="plate" x="176" width="1568" height="{h}" fill="#101423" fill-opacity=".92"/><rect id="accent" x="176" width="14" height="{h}" fill="{c}"/>{label}<text id="dialogue" x="960" y="{h // 2 + int(size * 0.34)}" text-anchor="middle" font-size="{size}" fill="white">{escape(text)}</text></g></svg>'


def rank(events, fx, p):
    beats = {r["frame"]: r["beat"] for r in events}
    result = []
    for cue in fx:
        beat = beats.get(cue["frame"], "")
        stat = p.get("intent", {}).get(beat, {})
        count = stat.get("n", 0)
        score = stat.get("rate", 0) if count >= 12 else 0
        result.append(dict(cue, beat=beat, examples=count, rate=score, reviewOnly=True))
    return sorted(result, key=lambda r: (-r["rate"], r["at"]))


def export(folder):
    import studio as s

    p = s.read(folder / "profile.json")
    rows = s.read(folder / "ready.json")
    cues = rows["graphics"]
    flags = set(rows["flags"])
    labels = s.read(folder / "direction.json")
    dest = folder / "concepts"
    dest.mkdir()
    seen = set()
    for r, l in zip(cues, labels, strict=True):
        if r["start"] != l["frame"]:
            raise ValueError("Cue mismatch")
        speaker = l["speaker"] if l["confirmed"] else ""
        key = (speaker, l["style"])
        if r["start"] in flags or key in seen:
            continue
        style = recipe(p, l["style"], speaker)
        svg = proof(r, style, speaker)
        if svg:
            (dest / f"{r['start']}.svg").write_text(svg)
            seen.add(key)
    events = s.read(folder / "intent.json") if (folder / "intent.json").exists() else []
    s.dump(dest / "ranked.json", rank(events, s.read(folder / "auditions.json"), p))

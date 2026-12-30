"""Review-derived title choices and visual context for a local rough cut."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def learn(pairs):
    votes = defaultdict(Counter)
    for pair in pairs:
        if pair.get("approved") is not True:
            continue
        role = pair["role"]
        if role not in ("question", "reply", "focus", "reaction", "group", "talk"):
            continue
        style = pair["design"]
        if type(style) is not int or not 1 <= style <= 5:
            raise ValueError("style")
        votes[role][style] += 1
    return {
        role: {"design": v.most_common()[0][0], "samples": v.total()}
        for role, v in votes.items()
        if v.total() >= 3 and v.most_common()[0][1] / v.total() >= 0.67
    }


def writer_score(generated, approved, fps):
    from difflib import SequenceMatcher

    if not approved:
        raise ValueError("No independently reviewed titles")
    used = set()
    scores = []
    for ref in approved:
        candidates = [
            (abs(g["start"] - ref["start"]), i)
            for i, g in enumerate(generated)
            if i not in used and abs(g["start"] - ref["start"]) <= fps * 0.5
        ]
        if not candidates:
            continue
        _, idx = min(candidates)
        used.add(idx)
        scores.append(
            SequenceMatcher(None, ref["text"], generated[idx]["text"]).ratio()
        )
    return {
        "references": len(approved),
        "generated": len(generated),
        "paired": len(scores),
        "textSimilarity": round(sum(scores) / len(scores), 4) if scores else None,
    }


def context(rows, ideas, vision, cuts, fps, profile, locked=False):
    learned = profile.get("reviewStyles", {})
    for r, tag in zip(rows, ideas, strict=True):
        start = r["start"] / fps
        shots = [v for v in vision if start <= v["t"] < r["end"] / fps]
        mouth = max((s.get("mouth", 0) for s in shots), default=0)
        cut = any(abs(t - start) < 0.4 for t in cuts)
        multi = any(len(s.get("faces", [])) >= 2 for s in shots)
        category = (
            "cut"
            if cut
            else "group"
            if multi
            else "reaction"
            if mouth > 0.05
            else "speech"
        )
        tag["scene"] = category
        role = tag["role"]
        vote = learned.get(role, {})
        design = vote.get("design") if vote.get("samples", 0) >= 3 else None
        if design is None:
            design = {"question": 2, "reply": 3, "focus": 4, "reaction": 3}.get(role, 1)
            if multi and role == "talk":
                design = 2
        if (
            not locked
            and not r.get("design")
            and type(design) is int
            and 1 <= design <= 5
        ):
            r["design"] = design
        tag["reviewDesign"] = r.get("design", design)


def color_effects(cues, ideas, bank):
    import intent

    by_frame = {i["frame"]: i for i in ideas}
    prior = []
    for cue in cues:
        idea = by_frame[cue["frame"]]
        scene = idea.get("scene", "speech")
        cue["scene"] = scene
        if scene != "speech":
            cue["band"] = {"cut": "low", "reaction": "high", "group": "mid"}[scene]
        sound = intent.soundfile(bank, cue["band"], idea["role"], prior)
        cue["file"] = sound.name if sound and sound.is_file() else None


def native_risk(rows, vision, fps):
    risks = []
    for i, r in enumerate(rows, 1):
        if any(
            r["start"] / fps - 0.2 <= v["t"] < r["end"] / fps + 0.2
            and any(
                t + b > 0.76 and l < 0.82 and l + a > 0.18
                for l, t, a, b in v.get("text", [])
            )
            for v in vision
        ):
            risks.append(i)
    return {"checkBottomTitles": risks, "defaultPositionOnly": True}


def handoff(folder, rows, ideas, fps):
    import xml.etree.ElementTree as ET

    import studio

    # Create a second timeline without baked graphics for native SRT import.
    studio.dump(
        folder / "native-risk.json",
        native_risk(rows, studio.read(folder / "vision.json"), fps),
    )
    doc = ET.parse(folder / "Director.xml")
    video = doc.find(".//sequence/media/video")
    tracks = video.findall("track")
    if len(tracks) != 2:
        raise ValueError("Unexpected video layout")
    video.remove(tracks[1])
    doc.find(".//sequence/name").text = "Director Native 10"
    doc.write(folder / "Native.xml", encoding="utf-8", xml_declaration=True)
    studio.dump(
        folder / "approval.json",
        [
            {
                "start": r["start"],
                "role": i["role"],
                "design": r["design"],
                "approved": False,
            }
            for r, i in zip(rows, ideas, strict=True)
        ],
    )
    studio.dump(
        folder / "handoff.json",
        {
            "fps": fps,
            "captions": len(rows),
            "flags": sum(bool(r.get("check")) for r in rows),
            "native": ["Native.xml", "captions.srt"],
            "styled": "Director.xml",
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("approved", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--generated", type=Path)
    p.add_argument("--fps", type=float, default=25)
    a = p.parse_args()
    data = json.loads(a.approved.read_text())
    result = (
        writer_score(json.loads(a.generated.read_text()), data, a.fps)
        if a.generated
        else learn(data)
    )
    with a.output.open("x") as f:
        json.dump(result, f, indent=2)

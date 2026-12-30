"""Generate a minimal local support report. Never include the source path or dialogue."""

import json
import os
import sys
import wave
from pathlib import Path


def audit(folder):
    from fractions import Fraction

    import av

    def read(name):
        return json.loads((folder / name).read_text())

    m = read("ready.json")
    rate = Fraction(m["rate"])
    frames = m["frames"]
    if m.get("schema") != 1 or frames <= 0 or rate <= 0:
        raise ValueError("Select a video review package")
    warnings = []
    if len(m["graphics"]) != m["cues"]:
        warnings.append("cue-count")
    end = 0
    for cue in m["graphics"]:
        if not end <= cue["start"] < cue["end"] <= frames or not cue["text"].strip():
            warnings.append("cue-range")
        end = cue["end"]
    for name in ("picture.mp4", "titles.mov", "preview.mp4"):
        with av.open(str(folder / name)) as movie:
            v = movie.streams.video[0]
            if v.frames != frames or v.average_rate != rate:
                warnings.append(name)
    for name in ("program.wav", "effects.wav", "levelled.wav"):
        if name == "levelled.wav" and not (folder / "music.wav").exists():
            continue
        with wave.open(str(folder / name)) as f:
            delta = f.getnframes() - frames * f.getframerate() / rate
            if f.getframerate() != 48000 or not 0 <= delta < 1:
                warnings.append(name)
    if (folder / "monitor.wav").exists() and read("level.json").get(
        "withinTolerance"
    ) is not True:
        warnings.append("loudness")
    if read("qc.json").get("collisions", 0):
        warnings.append("placement")
    if (folder / "guide.json").exists():
        from spotting import signature

        if read("guide.json").get("timeline") != signature(folder / "ready.json"):
            warnings.append("stale-guide")
    return {
        "build": "10.0 RC",
        "status": "REVIEW" if not warnings else "HOLD",
        "frames": frames,
        "cues": m["cues"],
        "flagged": len(m["flags"]),
        "technical": sorted(set(warnings)),
        "editorialApprovalRequired": True,
    }


if __name__ == "__main__":
    os.umask(0o077)
    report = audit(Path(sys.argv[1]))
    with open(sys.argv[2], "x") as f:
        json.dump(report, f, indent=2)
    print(report["status"])

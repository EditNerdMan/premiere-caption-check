"""Render a separate, reference-timed audition for a fieldmix package."""

from pathlib import Path
import os
import xml.etree.ElementTree as ET

import numpy as np
import studio as s
import soundstage
import level
import wave


def plan(hits, words):
    accepted = []
    for hit in sorted(hits, key=lambda h: h["at"]):
        at = hit["at"]
        if accepted and at - accepted[-1]["at"] < 1.5:
            continue
        if not any(a < at + 0.24 and b > at - 0.04 for a, b, _, _ in words):
            accepted.append({"at": at, "band": hit["band"]})
    return accepted


def render(root):
    root = Path(root).resolve()
    out = root / "Reference"
    cues = plan(s.read(root / "mapped-onsets.json"), s.read(root / "words.json"))
    if not cues:
        raise ValueError("No clear reference onsets")
    out.mkdir()
    with wave.open(str(root / "program.wav"), "rb") as src:
        count = src.getnframes()
    frames = np.zeros(count, np.float32)
    for c in cues:
        i = round(c["at"] * 48000)
        signal = s.effect(c["band"], s.HERE / "defaults/fx")[:11520].copy()
        if not 0 <= i < i + len(signal) <= count:
            raise ValueError("Timing outside programme")
        signal[-960:] *= np.linspace(1, 0, 960)
        frames[i : i + len(signal)] += signal * 10 ** ((-28 - s.db(signal)) / 20)
    with wave.open(str(out / "effects.wav"), "wb") as f:
        f.setparams((1, 2, 48000, 0, "NONE", ""))
        f.writeframes((frames * 32767).astype("<i2").tobytes())
    s.dump(out / "timing.json", cues)
    print("reference-assisted", len(cues), s.db(frames), flush=True)
    result = soundstage.mix(
        root / "program.wav",
        root / "music.wav",
        out / "effects.wav",
        out / "monitor.wav",
        cuts=s.read(root / "cuts.json"),
    )
    s.dump(out / "mix.json", result)
    level.export(out)
    print(s.read(out / "level.json"), flush=True)


def handoff(root):
    root = Path(root).resolve()
    out = root / "Reference"
    for name, asset in [
        ("Mix", "levelled.wav"),
        ("Speech", "levelled.wav"),
        ("Stems", "effects.wav"),
    ]:
        doc = ET.parse(root / (name + ".xml"))
        doc.find(".//sequence/name").text = "Review " + name
        files = [f for f in doc.findall(".//file") if f.findtext("name") == asset]
        if len(files) != (1 if name == "Stems" else 2):
            raise ValueError("Unexpected audio channel layout")
        for f in files:
            f.find("pathurl").text = (
                (out / asset).as_uri().replace("file:///", "file://localhost/", 1)
            )
        doc.write(out / (name + ".xml"), encoding="utf-8", xml_declaration=True)
    s.ff(
        "-n",
        "-i",
        root / "preview.mp4",
        "-i",
        out / "levelled.wav",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        out / "Review.mp4",
    )


if __name__ == "__main__":
    import sys

    os.umask(0o077)
    render(sys.argv[1])
    handoff(sys.argv[1])

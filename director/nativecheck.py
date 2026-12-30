"""Read Premiere's saved caption times. Export a separate SRT only for a measured short tail."""

import argparse
import gzip
import json
import xml.etree.ElementTree as ET
from fractions import Fraction
from pathlib import Path

from studio import clock


def inspect(project, meta):
    with gzip.open(project) as f:
        doc = ET.parse(f)
    if (
        len(doc.findall("Sequence")) != 1
        or len(doc.findall("CaptionDataClipTrack")) != 1
    ):
        raise ValueError("Use one sequence and one caption track")
    fps = Fraction(meta["rate"])
    ticks = Fraction(254016000000, 1) / fps
    expected = [(r["start"], r["end"]) for r in meta["graphics"]]
    actual = sorted(
        (int(i.findtext(".//Start")) / ticks, int(i.findtext(".//End")) / ticks)
        for i in doc.findall("CaptionDataClipTrackItem")
    )
    if not expected or len(actual) != len(expected):
        raise ValueError("Cue count mismatch")
    return [
        (i, x - a, y - b)
        for i, ((x, y), (a, b)) in enumerate(zip(actual, expected, strict=True))
        if x != a or y != b
    ]


def correction(meta, diff):
    rows = meta["graphics"]
    if diff != [(len(rows) - 1, 0, -1)] or rows[-1]["end"] >= meta["frames"]:
        raise ValueError("Expected only a one-frame short tail with room")
    fps = float(Fraction(meta["rate"]))
    return "".join(
        f"{i}\n{clock(r['start'], fps)} --> {clock(r['end'] + (i == len(rows)), fps)}\n{r['text']}\n\n"
        for i, r in enumerate(rows, 1)
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("project", type=Path)
    p.add_argument("ready", type=Path)
    p.add_argument("--retry", type=Path)
    a = p.parse_args()
    m = json.loads(a.ready.read_text())
    delta = inspect(a.project, m)
    print(len(m["graphics"]), delta)
    if a.retry:
        s = correction(m, delta)
        with a.retry.open("x") as f:
            f.write(s)

"""Local spotting. Keep dialogue predictions, guide events and mix references separate."""

import csv
import hashlib
import itertools
import json
import math
import os
import wave
from pathlib import Path

import numpy as np


def signature(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def snap(candidates, words):
    """Anchor a reaction to the last word rather than the caption reading tail."""
    ends = sorted(float(w[1]) for w in words if float(w[3]) >= 0.5)
    result = []
    for cue in candidates:
        t = cue["at"]
        match = max((e for e in ends if t - 0.65 <= e <= t + 0.04), default=None)
        at = round(match + 0.04, 4) if match is not None else t
        result.append(dict(cue, at=at, source="speech", reviewOnly=True))
    return result


def detect(path, seconds):
    import stems

    x, db = stems.envelope(path, seconds)
    return onsets(x, db)


def onsets(x, db):
    events = []
    for i in np.flatnonzero(db > -48):
        if events and i / 50 - events[-1]["at"] < 0.28:
            continue
        floor = float(np.median(db[max(0, i - 10) : i])) if i else -100
        if db[i] - floor < 10:
            continue
        part = x[i * 320 : i * 320 + 3200]
        if len(part) < 640:
            continue
        power = np.abs(np.fft.rfft(part * np.hanning(len(part)))) ** 2
        if power.sum() <= 0:
            continue
        hz = float(np.average(np.fft.rfftfreq(len(part), 1 / 16000), weights=power))
        events.append(
            {
                "at": float(i / 50),
                "band": "low" if hz < 650 else "mid" if hz < 2200 else "high",
                "rise": round(float(db[i]) - floor, 2),
                "peak": round(float(20 * np.log10(np.max(np.abs(part)) + 1e-9)), 1),
                "source": "guide",
                "reviewOnly": True,
            }
        )
    return events


def score(cues, hits, tol=0.25):
    if not math.isfinite(tol) or tol < 0:
        raise ValueError("Tolerance")
    a = sorted(float(c["at"]) for c in cues)
    b = sorted(float(h["t"]) for h in hits)
    if any(not math.isfinite(t) or t < 0 for t in a + b):
        raise ValueError("Invalid time")
    errors = []
    i = j = 0
    while i < len(a) and j < len(b):
        delta = a[i] - b[j]
        if abs(delta) <= tol:
            errors.append(abs(delta))
            i += 1
            j += 1
        elif delta < 0:
            i += 1
        else:
            j += 1

    def ratio(n, d):
        return round(n / d, 5) if d else None

    n = len(errors)
    return {
        "proposed": len(a),
        "reference": len(b),
        "matched": n,
        "precision": ratio(n, len(a)),
        "recall": ratio(n, len(b)),
        "f1": ratio(2 * n, len(a) + len(b)),
        "medianMs": round(float(np.median(errors)) * 1000, 1) if errors else None,
    }


def write_sheet(out, events, fps):
    sheet = signature(out.with_suffix(".json"))
    with out.open("x", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "frame", "seconds", "band", "approved", "gain_db", "sheet"])
        for i, e in enumerate(events):
            w.writerow([i, round(e["at"] * fps), e["at"], e["band"], 0, -28, sheet])


def guide(folder, path):
    from fractions import Fraction

    import studio as s

    meta = s.read(folder / "ready.json")
    fps = float(Fraction(meta["rate"]))
    seconds = meta["frames"] / fps
    if path.resolve() in [
        (folder / k).resolve() for k in ["program.wav", "monitor.wav", "music.wav"]
    ]:
        raise ValueError("Choose isolated guide effects")
    if (folder / "guide.csv").exists() or (folder / "guide.json").exists():
        raise ValueError("Existing guide. Use a new package.")
    events = detect(path, seconds)
    record = {
        "sha256": signature(path),
        "timeline": signature(folder / "ready.json"),
        "duration": seconds,
        "events": events,
    }
    with (folder / "guide.json").open("x") as f:
        json.dump(record, f, indent=2)
    write_sheet(folder / "guide.csv", events, fps)
    return record


def decisions(rows, events, duration):
    if len(rows) != len(events):
        raise ValueError("Missing rows")
    chosen = []
    for i, (r, e) in enumerate(zip(rows, events, strict=True)):
        if int(r["id"]) != i or r["approved"] not in ("0", "1"):
            raise ValueError("Check order or approval")
        if r["approved"] == "0":
            continue
        at = float(r["seconds"])
        db = float(r["gain_db"])
        if not 0 <= at < duration or abs(at - e["at"]) > 0.5 or not -48 <= db <= -18:
            raise ValueError("Check time or gain")
        chosen.append({"id": i, "at": at, "gain": db})
    if not chosen:
        raise ValueError("Approve at least one event")
    return chosen


def render(folder, path, out):
    import soundstage
    import studio as s

    record = s.read(folder / "guide.json")
    if (
        signature(path) != record["sha256"]
        or signature(folder / "ready.json") != record["timeline"]
    ):
        raise ValueError("Source or timeline changed")
    events = record["events"]
    with (folder / "guide.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
        sheet = signature(folder / "guide.json")
        if any(r.get("sheet") != sheet for r in rows):
            raise ValueError("Wrong guide sheet")
        chosen = decisions(rows, events, record["duration"])
    audio_only = s.read(folder / "ready.json").get("schema") == "audio-only"
    dialogue = folder / ("dialogue.wav" if audio_only else "program.wav")
    music = folder / ("bed.wav" if audio_only else "music.wav")
    with wave.open(str(dialogue)) as f:
        if f.getframerate() != 48000:
            raise ValueError("48 kHz timeline required")
        n = f.getnframes()
    source = s.pcm(path, 48000)
    # Restrict each cut to its next detected onset. No implicit approval of later hits.
    cuts = []
    for c in chosen:
        i = c["id"]
        start = round(events[i]["at"] * 48000)
        end = min(
            start + 48000,
            round(events[i + 1]["at"] * 48000) if i + 1 < len(events) else len(source),
        )
        pos = round(c["at"] * 48000)
        sig = source[start : min(end, start + n - pos)].copy()
        if len(sig) < 96 or np.max(np.abs(sig)) < 1e-5:
            raise ValueError("Empty event")
        sig *= 10 ** (c["gain"] / 20) / np.max(np.abs(sig))
        fade = min(len(sig) // 2, 960)
        sig[:48] *= np.linspace(0, 1, 48)
        sig[-fade:] *= np.linspace(1, 0, fade)
        cuts.append((pos, sig))
    cuts.sort(key=lambda x: x[0])
    if any(a + len(x) > b for (a, x), (b, _) in itertools.pairwise(cuts)):
        raise ValueError("Overlapping selections")
    out.mkdir(mode=0o700)
    with wave.open(str(out / "guide-approved.wav"), "wb") as f:
        f.setparams((1, 2, 48000, 0, "NONE", ""))
        pos = 0
        for at, sig in cuts:
            while pos < at:
                k = min(48000, at - pos)
                f.writeframesraw(bytes(2 * k))
                pos += k
            f.writeframesraw(np.rint(sig * 32767).astype("<i2").tobytes())
            pos += len(sig)
        while pos < n:
            k = min(48000, n - pos)
            f.writeframesraw(bytes(2 * k))
            pos += k
    s.dump(out / "selection.json", chosen)
    if music.exists():
        import level

        room = folder / "ambience.wav"
        soundstage.mix(
            dialogue,
            music,
            out / "guide-approved.wav",
            out / "monitor.wav",
            room if room.exists() else None,
        )
        level.export(out)


if __name__ == "__main__":
    import sys

    os.umask(0o077)
    if len(sys.argv) == 3:
        guide(*map(Path, sys.argv[1:]))
    else:
        render(*map(Path, sys.argv[1:]))

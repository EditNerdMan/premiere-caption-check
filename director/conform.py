"""Map voice-clock events to picture time, retaining unresolved originals for review."""

import wave

import numpy as np

import align


def relocate(cues, report, fps, total):
    accepted = []
    pending = []
    for cue in cues:
        left, right = cue["start"] / fps, cue["end"] / fps
        points = [left, right]
        if "fxSeconds" in cue:
            points.append(cue["fxSeconds"])
        offsets = [
            s["offset_s"]
            for s in report["spans"]
            if s["start"] + 0.1 <= min(points) - s["offset_s"]
            and max(points) - s["offset_s"] <= s["end"] - 0.1
        ]
        if len(offsets) != 1:
            pending.append(cue)
            continue
        d = offsets[0]
        a, b = round((left - d) * fps), round((right - d) * fps)
        if not (0 <= a < b <= total) or (accepted and a < accepted[-1]["end"]):
            pending.append(cue)
            continue
        row = {**cue, "start": a, "end": b}
        if "fxSeconds" in cue:
            row["fxSeconds"] = round(cue["fxSeconds"] - d, 5)
        accepted.append(row)
    return accepted, pending


def splice(ref, voice, dest, spans, start):
    with (
        wave.open(str(ref)) as base,
        wave.open(str(voice)) as stem,
        wave.open(str(dest), "wb") as out,
    ):
        if base.getparams()[:3] != stem.getparams()[:3] or base.getsampwidth() != 2:
            raise ValueError("PCM16 format mismatch")
        out.setparams(base.getparams())
        hz = base.getframerate()
        channels = base.getnchannels()
        total = base.getnframes()
        done = 0

        def copy_until(stop):
            while base.tell() < stop:
                data = base.readframes(min(hz, stop - base.tell()))
                if not data:
                    raise ValueError("Truncated guide")
                out.writeframesraw(data)

        for s in spans:
            first = max(0, round((s["start"] - start) * hz))
            last = min(total, round((s["end"] - start) * hz))
            pos = first + round((start + s["offset_s"]) * hz)
            if first >= last or pos < 0 or pos + last - first > stem.getnframes():
                continue
            if first < base.tell():
                raise ValueError("Overlapping spans")
            copy_until(first)
            stem.setpos(pos)
            while base.tell() < last:
                i = base.tell()
                n = min(hz, last - i)
                t = np.arange(i, i + n)
                fade = np.clip(np.minimum(t - first, last - 1 - t) / (0.012 * hz), 0, 1)
                weight = np.repeat(fade, channels)
                x = np.frombuffer(base.readframes(n), "<i2")
                y = np.frombuffer(stem.readframes(n), "<i2")
                out.writeframesraw(
                    np.rint(x * (1 - weight) + y * weight).astype("<i2").tobytes()
                )
                done += n
        copy_until(total)
        return {"sourceFrames": done, "guideFrames": total - done, "sampleRate": hz}


def prepare(src, voice, out, start, seconds):
    import studio

    report = align.analyze(align.energy(src), align.energy(voice))
    studio.dump(out / "alignment.json", report)
    if not report["spans"]:
        raise ValueError("No stable dialogue alignment")
    guide = out / "guide-source.wav"
    stem = out / "voice-source.wav"
    for p, path, args in [
        (src, guide, ["-ss", start, "-t", seconds]),
        (voice, stem, []),
    ]:
        studio.ff(
            *args,
            "-i",
            p,
            "-map",
            "0:a:0",
            "-ar",
            studio.SR,
            "-ac",
            2,
            "-c:a",
            "pcm_s16le",
            path,
        )
    stats = splice(guide, stem, out / "program.wav", report["spans"], start)
    studio.dump(out / "conform.json", stats)
    if not stats["sourceFrames"]:
        raise ValueError("No match in selected range")
    return stats


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path

    import studio

    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("report", "cues", "output"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--fps", type=float, required=True)
    parser.add_argument("--frames", type=int, required=True)
    opt = parser.parse_args()
    if not (1 <= opt.fps <= 240 and opt.frames > 0):
        parser.error("Invalid timeline")
    cues = json.loads(opt.cues.read_text())
    ok, review = relocate(cues, json.loads(opt.report.read_text()), opt.fps, opt.frames)
    opt.output.mkdir()
    for name, rows in [("placed", ok), ("review", review)]:
        studio.dump(opt.output / (name + ".json"), rows)
    (opt.output / "placed.srt").write_text(
        "".join(
            f"{i}\n{studio.clock(r['start'], opt.fps)} --> {studio.clock(r['end'], opt.fps)}\n{r['text']}\n\n"
            for i, r in enumerate(ok, 1)
        )
    )

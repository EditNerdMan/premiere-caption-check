"""Create a review-only Premiere timeline without re-encoding long video."""

import math
import shutil
import wave
import xml.etree.ElementTree as ET

import av
from PIL import Image

import show_pass
import soundstage
import studio as s


def passes_meter(values):
    loudness, peak = values.get("integratedLUFS"), values.get("truePeakDBTP")
    return (loudness is not None and peak is not None
            and math.isfinite(loudness) and math.isfinite(peak)
            and abs(loudness + 24) <= 0.5 and peak <= -2)


def export(src, out, plan):
    if not plan["mixed"] or plan.get("approved_fx") or plan.get("protect"):
        raise ValueError(
            "Timeline preview requires mixed input without extra regions or approved sounds"
        )
    with av.open(str(src / "picture.mp4")) as f:
        video = f.streams.video[0]
        rate = s.Fraction(video.average_rate.numerator, video.average_rate.denominator)
        total = video.frames
        if (
            rate != s.Fraction(30000, 1001)
            or video.start_time
            or (video.width, video.height) != (1920, 1080)
            or total <= 0
        ):
            raise ValueError("Use conformed HD video")
    fps = float(rate)
    with wave.open(str(src / "program.wav")) as f:
        if (
            f.getframerate() != 48000
            or f.getnchannels() != 2
            or abs(f.getnframes() / 48000 - total / fps) > 1 / fps
        ):
            raise ValueError("Check audio alignment")
    vision = s.read(src / "vision.json")
    if not vision:
        raise ValueError("Missing visual inspection")
    out.mkdir()
    (out / "cards").mkdir()
    shutil.copyfile(src / "picture.mp4", out / "picture.mp4")
    style = plan["design"]
    rows = []
    held = []
    for i, (a, b, role, text, _) in enumerate(plan["script"], 1):
        start, end = round(a * fps), round(b * fps)
        if (
            not 0 <= start < end <= total
            or (rows and rows[-1]["end"] > start)
            or not text.strip()
            or len(text) > 45
        ):
            raise ValueError("Check title timing or length")
        row = {"start": start, "end": end, "text": text, "role": role, "kind": "focus"}
        p = {"y": style.get("treatment", {}).get("center", style["design"][3])}
        tile = show_pass.paint(style, row, 1920, 1080, 1)
        protect = style.get("treatment", {}).get("strap") and role != "speech"
        if protect:
            p["y"] = 0.68
        pos, flags = s.place(
            row,
            tile,
            1920,
            1080,
            p,
            vision,
            fps,
            [(0, 0.77, 1, 0.23)] if protect else [],
        )
        if protect and pos[1] + tile.height > 0.77 * 1080:
            raise ValueError("Lower third overlap")
        if len(text) / (b - a) > 12:
            flags.append("speed")
        if "bank" in plan and "collision" in flags:
            held.append(dict(row, flags=flags))
            continue
        row.update(x=pos[0], y=pos[1], flags=flags)
        canvas = Image.new("RGBA", (1920, 1080))
        canvas.alpha_composite(tile, pos)
        canvas.save(out / f"cards/{len(rows) + 1:04}.png")
        rows.append(row)
    original = src / "program.wav"
    before = soundstage.meter(original)
    if any(
        before.get(k) is None or not math.isfinite(before[k])
        for k in ("truePeakDBTP", "integratedLUFS")
    ):
        s.dump(
            out / "audit.json",
            {"status": "HOLD", "reason": "missing audio measurement", "before": before},
        )
        raise ValueError("Hold silent or unmeasurable program audio")
    gain = min(10, -24 - before["integratedLUFS"], -2.2 - before["truePeakDBTP"])
    if not math.isfinite(gain):
        raise ValueError("Invalid audio")
    mixed = out / "levelled.wav"
    s.ff("-i", original, "-af", f"volume={gain}dB", "-c:a", "pcm_s24le", mixed)
    after = soundstage.meter(mixed)
    limited = False
    # Only recover small peak-constrained shortfalls on a review copy.
    if (after.get("integratedLUFS") is not None
            and -26 <= after["integratedLUFS"] < -24.5 and gain < 9):
        candidate = out / "limited.wav"
        trial_gain = min(10, -24 - before["integratedLUFS"])
        s.ff("-i", original, "-af",
             f"volume={trial_gain}dB,aresample=192000,"
             "alimiter=limit=0.75:attack=5:release=80:level=0:latency=1,aresample=48000",
             "-c:a", "pcm_s24le", candidate)
        trial = soundstage.meter(candidate)
        with av.open(str(candidate)) as f, av.open(str(mixed)) as g:
            x, y = f.streams.audio[0], g.streams.audio[0]
            aligned = x.duration is not None and x.duration == y.duration and x.time_base == y.time_base
        if aligned and passes_meter(trial):
            mixed, gain, after, limited = candidate, trial_gain, trial, True
    passed = passes_meter(after)
    s.dump(
        out / "audit.json",
        {
            "status": "REVIEW" if passed else "HOLD",
            "limited": limited,
            "held": held,
            "rows": rows,
            "before": before,
            "after": after,
            "gain": gain,
        },
    )
    if not passed:
        raise ValueError("Hold for loudness correction")
    s.xmlfile(out, rows, rate, 1920, 1080, total)
    xml = out / "Director.xml"
    doc = ET.parse(xml)
    audio = doc.find(".//sequence/media/audio")
    audio.remove(audio.findall("track")[2])
    for clip in audio.findall("track/clipitem"):
        clip.find("name").text = mixed.name
        clip.find("file/name").text = mixed.name
        clip.find("file/pathurl").text = (
            mixed.resolve().as_uri().replace("file:///", "file://localhost/", 1)
        )
        clip.find("file/.//depth").text = "24"
    doc.find(".//sequence/name").text = "Director Timeline Review"
    doc.write(xml, encoding="utf-8", xml_declaration=True)
    xml.rename(out / "DirectorMix.xml")

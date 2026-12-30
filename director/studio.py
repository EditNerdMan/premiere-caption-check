"""Local broadcast rough cut. All times are relative to the new sequence."""

import argparse
import base64
import csv
import functools
import json
import math
import operator
import os
import re
import subprocess
import wave
import xml.etree.ElementTree as ET
from collections import Counter
from fractions import Fraction
from pathlib import Path

import av
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageColor, ImageDraw

import broadcast
import designbank
import direction
import editorial
import localfonts
import personal
import production
import soundstage
import title_runs

HERE = Path(__file__).resolve().parent
FF = imageio_ffmpeg.get_ffmpeg_exe()
SR = 48000


def run(*args):
    subprocess.run(list(map(str, args)), check=True)


def ff(*args):
    run(FF, "-nostdin", "-loglevel", "error", "-xerror", *args)


def dump(p, data):
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2))


def read(p):
    return json.loads(p.read_text())


def pcm(path, rate=SR, limit=None):
    args = [FF, "-nostdin", "-loglevel", "error", "-xerror", "-i", str(path)]
    if limit:
        args += ["-t", str(limit)]
    return np.frombuffer(
        subprocess.check_output(
            args + ["-ac", "1", "-ar", str(rate), "-f", "f32le", "-"]
        ),
        np.float32,
    )


def transcribe(path, model):
    audio = pcm(path, 16000)
    if len(audio) == 0 or not audio.any():
        return []
    import mlx_whisper

    os.environ["HF_HUB_OFFLINE"] = "1"
    data = mlx_whisper.transcribe(
        audio,
        path_or_hf_repo=str(model),
        language="ko",
        word_timestamps=True,
        condition_on_previous_text=False,
        verbose=None,
    )
    words = []
    for s in data["segments"]:
        for w in s["words"]:
            words.append((w["start"], w["end"], w["word"], w.get("probability", 0)))
    return words


def lines(words):
    a = b = low = 0
    part = ""
    for start, end, word, prob in words:
        if not word.strip():
            continue
        if (
            part
            and not (
                part.endswith("지") and word.strip().startswith(("않", "못", "말"))
            )
            and (
                start - b > 0.52
                or end - a > 4.2
                or len(part + word) > 29
                or (len(part) > 3 and re.search(r"[.?!…]$", part))
            )
        ):
            yield a, b, part, low
            part = ""
        if not part:
            a = start
            low = 1
        b = end
        part = (part + word).strip()
        low = min(low, prob)
    if part:
        yield a, b, part, low


def classify(text):
    if re.search(r"[?？]|(?:나요|까요|니|는가|습니까)[.!… ]*$", text):
        return "question"
    if re.search(
        r"!|보시죠|진짜|정말|대박|처음|결국|절대|가장|중요|딱 |무조건|바로 |[0-9]+(?:만|억|명|원)",
        text,
    ):
        return "focus"
    return "talk"


def timeline(words, fps, total):
    rows = []
    for a, b, text, prob in lines(words):
        start = max(0, round(a * fps))
        if start >= total:
            continue
        if rows and start <= rows[-1]["start"]:
            rows[-1]["text"] += " " + text
            rows[-1]["end"] = min(total, max(rows[-1]["end"], round(b * fps)))
            rows[-1]["check"] = "timing"
            continue
        if rows:
            rows[-1]["end"] = min(rows[-1]["end"], start)
        end = min(total, max(start + round(0.85 * fps), round((b + 0.11) * fps)))
        rows.append(
            {
                "start": start,
                "end": end,
                "text": text,
                "kind": classify(text),
                "check": "ASR" if prob < 0.48 else "",
            }
        )
    return rows


def palette(pixels):
    colors = Counter()
    for rgb in pixels:
        if max(rgb) - min(rgb) > 48 and max(rgb) > 140:
            colors[tuple(min(255, (c // 24) * 24 + 12) for c in rgb)] += 1
    return ["#{:02x}{:02x}{:02x}".format(*rgb) for rgb, _ in colors.most_common(5)]


def profile(data, pdf=None):
    cues = [c for c in data["cues"] if c["confidence"] >= 0.5]
    hits = [h for h in data["hits"] if h.get("cue") is not None]
    colors = palette(ImageColor.getrgb(c["ink"]) for c in cues)
    pages = []
    if pdf:
        import pypdfium2 as pdfium

        doc = pdfium.PdfDocument(str(pdf))
        for i in range(min(len(doc), 24)):
            page = doc[i]
            im = page.render(scale=640 / max(page.get_size())).to_pil().convert("RGB")
            pages.append(palette(im.get_flattened_data()))
            page.close()
        doc.close()

    def median(items, fallback):
        return float(np.median(items)) if items else fallback

    return {
        "version": 1,
        "colors": colors,
        "pages": pages,
        "layout": direction.structure(pdf) if pdf else [],
        "heights": {
            k: round(median([c["h"] for c in cues if c["style"] == k], 0.05), 4)
            for k in ("lower", "display")
        },
        "y": median([c["y"] + c["h"] / 2 for c in cues if c["style"] == "lower"], 0.81),
        "band": Counter(h["band"] for h in hits).most_common(1)[0][0]
        if hits
        else "mid",
        "gap": max(4, min(12, (data["end"] - data["start"]) / max(1, len(hits)))),
        "matched": len(hits),
    }


def accent(p, page):
    if page and not 1 <= page <= len(p["pages"]):
        raise ValueError("PDF page unavailable")
    colors = (
        p["pages"][page - 1]
        if page
        else functools.reduce(operator.iadd, p["pages"], [])
    ) + p["colors"]
    rgb = ImageColor.getrgb(colors[0] if colors else "#58efc6")
    return tuple(round(v + (255 - v) * 0.34) for v in rgb)


def wrap(text, font, limit):
    seq = text.split()
    if font.getlength(text) <= limit:
        return text
    options = [" ".join(seq[:i]) + "\n" + " ".join(seq[i:]) for i in range(1, len(seq))]
    if not options:
        return text
    return min(options, key=lambda v: max(map(font.getlength, v.splitlines())))


def paint(row, p, design, color, W, H, factor=1):
    bold = row["kind"] != "talk"
    scale = min(H, W * 0.78) * factor
    size = round(
        scale
        * np.clip(
            p["heights"]["display" if bold else "lower"] * 1.12,
            0.064 if bold else 0.051,
            0.083 if bold else 0.061,
        )
    )
    while size >= 12:
        font = localfonts.font_for(p.get("font"), size, bold)
        txt = wrap(row["text"], font, W * (0.32 if factor in (0.81, 0.68) else 0.74))
        gap = int(size * 0.16)
        x, y, r, b = ImageDraw.Draw(Image.new("L", (1, 1))).multiline_textbbox(
            (0, 0), txt, font=font, spacing=gap, align="center"
        )
        if r - x <= W * 0.75 and b - y < H * 0.25:
            break
        size -= 1
    else:
        raise ValueError("Shorten long caption")
    pad = round(size * 0.52)
    w, h = r - x + pad * 2, b - y + round(pad * 1.38)
    plate = Image.new("RGBA", (math.ceil(w), math.ceil(h)))
    pen = ImageDraw.Draw(plate)
    dark = (10, 17, 30)
    if design == 4:
        pen.polygon(
            [(0, h - 1), (size * 0.3, 0), (w - 1, 0), (w - size * 0.3, h - 1)],
            fill=(*dark, 240),
        )
        pen.polygon(
            [(0, h - 1), (size * 0.3, 0), (size * 0.42, 0), (size * 0.12, h - 1)],
            fill=color,
        )
        pen.polygon(
            [
                (w - 1, 0),
                (w - size * 0.3, h - 1),
                (w - size * 0.42, h - 1),
                (w - size * 0.12, 0),
            ],
            fill=color,
        )
    elif design == 5:
        pen.rounded_rectangle(
            (0, 0, w - 1, h - 1),
            int(size * 0.15),
            fill=(*dark, 235),
            outline=color,
            width=max(2, round(size * 0.045)),
        )
        for xx in [pad * 0.4, w - pad * 0.4]:
            pen.ellipse(
                (
                    xx - pad * 0.08,
                    h * 0.5 - pad * 0.08,
                    xx + pad * 0.08,
                    h * 0.5 + pad * 0.08,
                ),
                fill=color,
            )
    elif design == 1:
        pen.rounded_rectangle((0, 0, w - 1, h - 1), int(0.23 * size), fill=(*dark, 224))
        pen.rounded_rectangle(
            (pad // 3, h * 0.25, pad // 3 + size * 0.07, h * 0.75), 2, fill=color
        )
    elif design == 2:
        pen.rounded_rectangle(
            (0, 0, w - 1, h - 1),
            int(0.42 * size),
            fill=color if bold else (248, 246, 236, 244),
        )
    else:
        pen.rounded_rectangle((0, h - size * 0.09, w - 1, h - 1), 2, fill=color)
    layers = p.get("layers", {})
    if layers and design != 2:
        offset = round(size * layers["shadow"])
        pen.multiline_text(
            (pad - x + offset, (h - b + y) // 2 - y + offset),
            txt,
            font=font,
            spacing=gap,
            align="center",
            fill=dark,
            stroke_width=offset,
            stroke_fill=dark,
        )
    pen.multiline_text(
        (pad - x, (h - b + y) // 2 - y),
        txt,
        font=font,
        spacing=gap,
        align="center",
        fill=dark if design == 2 else color if bold and design == 1 else "white",
        stroke_width=round(size * 0.075)
        if design == 3
        else round(size * layers.get("outline", 0))
        if design != 2
        else 0,
        stroke_fill=dark,
    )
    return plate


def place(row, plate, W, H, p, samples, fps, exclude):
    w, h = plate.width / W, plate.height / H
    margin = 1 if samples and samples[0].get("coarse") else 0.4
    targets = [
        s
        for s in samples
        if row["start"] / fps - margin <= s["t"] < row["end"] / fps + 0.11
    ]
    p = production.style(personal.tune(p, row), int(row.get("design") or 1))
    if p.get("brief"):
        p = editorial.template(p, row, int(row.get("design") or 1))
    p = designbank.apply(p, int(row.get("design") or 1))
    zones = (
        [(b, 0.035, 6) for s in targets for b in s["faces"]]
        + [(b, 0.012, 15) for s in targets for b in s.get("animals", [])]
        + [(b, 0.033, 2) for s in targets for b in s["text"]]
        + [(b, 0, 10000) for b in exclude]
    )

    def score(x, y):
        cost = 0
        for (l, t, a, b), margin, weight in zones:
            dx = max(0, min(x + w, l + a + margin) - max(x, l - margin))
            dy = max(0, min(y + h, t + b + margin) - max(y, t - margin))
            cost += weight * dx * dy / min(w * h, max(0.001, a * b))
        return cost

    options = []
    for cy in [
        p["y"],
        0.84,
        0.71,
        0.22,
        0.14,
        0.60,
        0.35,
        0.48,
        0.66,
        0.69,
        0.74,
        0.27,
        0.18,
        0.57,
        0.53,
        0.41,
        0.32,
    ]:
        for cx in [p.get("x", 0.5), 0.5, 0.29, 0.71, 0.07, 0.93, 0.38, 0.62]:
            x = min(0.93 - w, max(0.07, cx - w / 2))
            y = min(0.91 - h, max(0.09, cy - h / 2))
            options.append(
                (
                    score(x, y),
                    sum(
                        max(0, min(x + w, l + a) - max(x, l))
                        * max(0, min(y + h, t + b) - max(y, t))
                        for s in targets
                        for l, t, a, b in s.get("focus", [])
                        if a * b < 0.42
                    )
                    * 0.6
                    + abs(y + h / 2 - p["y"])
                    + abs(cx - p.get("x", 0.5)) * 0.65,
                    x,
                    y,
                )
            )
    cost, _, x, y = min(options)
    if cost and w < 0.86 and h < 0.82:
        # Look for narrow clear areas between tracked objects before shrinking.
        xs = {0.07, 0.93 - w}
        ys = {0.09, 0.91 - h}
        for (l, t, a, b), pad, _ in zones:
            xs.update([l - pad - w - 2 / W, l + a + pad + 2 / W])
            ys.update([t - pad - h - 2 / H, t + b + pad + 2 / H])

        def nearest(vals, lo, hi, to):
            return sorted(
                (v for v in vals if lo <= v <= hi), key=lambda v: (abs(v - to), v)
            )[:24]

        for yy in nearest(ys, 0.09, 0.91 - h, p["y"] - h / 2):
            for xx in nearest(xs, 0.07, 0.93 - w, 0.5 - w / 2):
                if not score(xx, yy):
                    x, y, cost = xx, yy, 0
                    break
            if not cost:
                break
    flags = []
    if cost > 0:
        flags.append("collision")
    if (
        not targets
        or len(targets)
        < (row["end"] - row["start"])
        / fps
        / (1 if samples and samples[0].get("coarse") else 0.4)
        - 1
    ):
        flags.append("vision")
    return (round(x * W), round(y * H)), flags


def db(signal):
    return 20 * math.log10(max(1e-7, float(np.max(np.abs(signal), initial=0))))


def effect(band, folder):
    if folder and (folder / (band + ".wav")).is_file():
        x = pcm(folder / (band + ".wav"), limit=0.55).copy()
        if db(x) < -70:
            raise ValueError("Empty effect")
        n = min(len(x), 1200)
        x[-n:] *= np.linspace(1, 0, n)
        return x
    t = np.arange(int(SR * 0.24)) / SR
    noise = np.random.default_rng(73).normal(size=t.size)
    smooth = np.convolve(noise, np.ones(25) / 25, mode="same")
    pulse = {
        "high": noise - smooth,
        "mid": smooth,
        "low": np.convolve(smooth, np.ones(120) / 120, mode="same"),
    }[band]
    return pulse * (1 - np.exp(-t * 600)) * np.exp(-t * 26)


def sounds(rows, fps, source, p, folder, out, mute):
    base = pcm(source)
    track = np.zeros_like(base)
    planned = personal.effects(rows, p, fps) if p.get("director") else {}
    import intent

    plan = (
        {r["frame"]: r for r in read(out.parent / "intent.json")}
        if (out.parent / "intent.json").exists()
        else {}
    )
    if plan:
        planned = {
            k: (r["at"], r["band"], r["peak"]) for k, r in plan.items() if r["selected"]
        }
    audition = out.parent / "roughcut-fx.json"
    if audition.exists():
        audition_rows = read(audition)
        planned = {c["frame"]: (c["at"], c["band"], -23) for c in audition_rows}
    previous = []
    last = -100
    for row in rows:
        sec = row["start"] / fps
        band = row.get("sound", "auto")
        ceiling = -18
        if band == "auto" and (p.get("director") or audition.exists()):
            sec, band, learned_peak = planned.get(row["start"], (sec, "off", -18))
            ceiling = max(-35, min(-18, learned_peak))
        if (
            mute
            or band == "off"
            or (band == "auto" and (row["kind"] == "talk" or sec - last < p["gap"]))
        ):
            row["sound"] = "off"
            continue
        if band == "auto":
            band = "high" if row["kind"] == "question" else p["band"]
        if band not in ("low", "mid", "high"):
            raise ValueError("Unknown sound")
        j = round(sec * SR)
        event = plan.get(row["start"], {})
        choice = intent.soundfile(folder, band, event.get("role"), previous)
        if audition.exists() and folder:
            selected = next(
                (c.get("file") for c in audition_rows if c["frame"] == row["start"]),
                None,
            )
            if (
                selected
                and Path(selected).name == selected
                and (folder / selected).is_file()
            ):
                choice = folder / selected
        if choice:
            signal = pcm(choice, limit=0.55).copy()
            event["asset"] = choice.name
        else:
            signal = effect(band, folder)
        signal = signal[: len(base) - j]
        if j >= len(base) or not len(signal):
            raise ValueError("Audio shorter than caption")
        local = base[max(0, j - SR // 6) : j + SR // 2]
        rms = 10 * math.log10(max(1e-9, float(np.mean(local**2))))
        peak = min(ceiling, max(-35, rms - 3))
        track[j : j + len(signal)] += signal * 10 ** ((peak - db(signal)) / 20)
        last = sec
        row.update(sound=band, peak=round(peak, 1))
    if p.get("director"):
        dump(
            out.parent / "timing.json",
            [
                {
                    "frame": r["start"],
                    "fxSeconds": round(
                        planned.get(r["start"], (r["start"] / fps,))[0], 4
                    ),
                    "band": r["sound"],
                    "peak": r.get("peak"),
                }
                for r in rows
                if r.get("sound") != "off"
            ],
        )
    if plan:
        dump(out.parent / "intent.json", list(plan.values()))
    if db(track) > -18:
        track *= 10 ** ((-18 - db(track)) / 20)
    with wave.open(str(out), "wb") as f:
        f.setparams((1, 2, SR, 0, "NONE", ""))
        f.writeframes((track * 32767).astype("<i2").tobytes())
    return db(track)


def xmlfile(out, rows, rate, W, H, total):
    def sub(parent, key, value=None, **attrs):
        item = ET.SubElement(parent, key, attrs)
        if value is not None:
            item.text = str(value)
        return item

    def timing(parent):
        node = sub(parent, "rate")
        sub(node, "timebase", round(rate))
        sub(node, "ntsc", "TRUE" if rate.denominator == 1001 else "FALSE")

    def videoformat(parent):
        sc = sub(parent, "samplecharacteristics")
        timing(sc)
        for k, v in [
            ("width", W),
            ("height", H),
            ("pixelaspectratio", "square"),
            ("fielddominance", "none"),
        ]:
            sub(sc, k, v)

    doc = ET.Element("xmeml", version="5")
    seq = sub(doc, "sequence", id="director")
    sub(seq, "name", "Director review")
    sub(seq, "duration", total)
    timing(seq)
    media = sub(seq, "media")
    vid = sub(media, "video")
    videoformat(sub(vid, "format"))
    audio = sub(media, "audio")

    def clip(track, path, num, start, end, kind, still=False, channel=1):
        c = sub(track, "clipitem", id=f"clip-{num}")
        sub(c, "name", path.name)
        sub(c, "duration", end - start)
        timing(c)
        for k, v in [("start", start), ("end", end), ("in", 0), ("out", end - start)]:
            sub(c, k, v)
        if still:
            sub(c, "stillframe", "TRUE")
            sub(c, "alphatype", "straight")
        file = sub(c, "file", id=f"asset-{num}")
        sub(file, "name", path.name)
        sub(
            file,
            "pathurl",
            path.resolve().as_uri().replace("file:///", "file://localhost/", 1),
        )
        timing(file)
        sub(file, "duration", end - start)
        m = sub(sub(file, "media"), kind)
        if kind == "video":
            videoformat(m)
            if still:
                sub(m, "stillframe", "TRUE")
        else:
            sc = sub(m, "samplecharacteristics")
            sub(sc, "depth", 16)
            sub(sc, "samplerate", SR)
            sub(m, "channelcount", 2 if path.name == "program.wav" else 1)
        st = sub(c, "sourcetrack")
        sub(st, "mediatype", kind)
        sub(st, "trackindex", channel)

    clip(sub(vid, "track"), out / "picture.mp4", 0, 0, total, "video")
    cards = sub(vid, "track")
    for i, row in enumerate(rows, 1):
        clip(
            cards, out / f"cards/{i:04}.png", i, row["start"], row["end"], "video", True
        )
    for i, name in enumerate(["program.wav", "program.wav", "effects.wav"]):
        clip(
            sub(audio, "track"),
            out / name,
            "a" + str(i),
            0,
            total,
            "audio",
            channel=2 if i == 1 else 1,
        )
    ET.indent(doc)
    ET.ElementTree(doc).write(
        out / "Director.xml", encoding="utf-8", xml_declaration=True
    )


def clock(frame, fps):
    m = round(frame * 1000 / fps)
    return f"{m // 3600000:02}:{m // 60000 % 60:02}:{m // 1000 % 60:02},{m % 1000:03}"


def review(out, rows, fps):
    srt = ""
    fields = [
        "start",
        "end",
        "text",
        "kind",
        "design",
        "sound",
        "peak",
        "check",
        "x",
        "y",
    ]
    with (out / "edit.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for i, row in enumerate(rows, 1):
            a = clock(row["start"], fps)
            text = row["text"]
            writer.writerow(
                {
                    **row,
                    "text": (
                        "'" + text
                        if text.startswith(("=", "+", "-", "@", "'"))
                        else text
                    ),
                }
            )
            srt += f"{i}\n{a} --> {clock(row['end'], fps)}\n{text}\n\n"
    (out / "captions.srt").write_text(srt)
    webpage(out, rows, fps)


def webpage(out, rows, fps):
    suggestions = out / "suggestions.json"
    data = {
        "decisions": read(out / "intent.json")
        if (out / "intent.json").exists()
        else [],
        "changes": read(out / "changes.json")
        if (out / "changes.json").exists()
        else [],
        "rows": rows,
        "fps": fps,
        "ideas": read(suggestions) if suggestions.exists() else [],
    }
    token = base64.b64encode(json.dumps(data, ensure_ascii=False).encode()).decode()
    (out / "index.html").write_text(
        (HERE / "review.html").read_text().replace("DATA_TOKEN", token)
    )


def render(out, rows, p, rate, W, H, total, opts):
    fps = float(rate)
    samples = read(out / "vision.json")
    if not samples:
        raise ValueError("No Vision samples")
    (out / "cards").mkdir()
    last = 0
    for i, row in enumerate(rows, 1):
        a, b = row["start"], row["end"]
        if (
            not last <= a < b <= total
            or not row["text"].strip()
            or row["kind"] not in ("talk", "focus", "question")
        ):
            raise ValueError(f"Invalid cue {i}")
        last = b
        design = int(
            row.get("design")
            or opts.design
            or p.get("preferred", {}).get(row["kind"])
            or {"talk": 1, "question": 2, "focus": 3}[row["kind"]]
        )
        if design not in (1, 2, 3, 4, 5):
            raise ValueError("Invalid design")
        tuned = production.style(personal.tune(p, row), design)
        if not opts.page:
            tuned = editorial.template(tuned, row, design)
        if not opts.page:
            tuned = designbank.apply(tuned, design)
        page = opts.page
        if not page and p.get("director") and tuned.get("pages"):
            page = 1 + (design - 1) % len(tuned["pages"])
        color = accent(tuned, page)
        plate = paint(row, tuned, design, color, W, H)
        pos, flags = place(row, plate, W, H, p, samples, fps, opts.exclude)
        if "collision" in flags:
            for factor in [0.9, 0.8, 0.81, 0.72, 0.68]:
                small = paint(row, tuned, design, color, W, H, factor)
                newpos, newflags = place(
                    row, small, W, H, p, samples, fps, opts.exclude
                )
                if "collision" not in newflags:
                    plate, pos, flags = small, newpos, newflags
                    break
        if len(row["text"]) * fps / (b - a) > 12 or b - a < fps * 0.7:
            flags.append("speed")
        row.update(
            design=design,
            x=pos[0],
            y=pos[1],
            check=" ".join(filter(None, [row.get("check", "")] + flags)),
        )
        img = Image.new("RGBA", (W, H))
        img.alpha_composite(plate, pos)
        img.save(out / f"cards/{i:04}.png", compress_level=2)
    sample = next((r for r in rows if r["kind"] != "talk"), rows[0])
    with av.open(str(out / "picture.mp4")) as video:
        v = video.streams.video[0]
        sec = sample["start"] / fps
        video.seek(int(sec / v.time_base), stream=v)
        frame = next(f.to_image() for f in video.decode(v) if f.time >= sec - 0.02)
    ref = personal.tune(p, sample)
    color = accent(ref, opts.page)
    strip = Image.new("RGB", (2400, round(480 * H / W)))
    for n in [1, 2, 3, 4, 5]:
        card = paint(sample, ref, n, color, W, H)
        canvas = frame.copy()
        canvas.paste(
            card, place(sample, card, W, H, p, samples, fps, opts.exclude)[0], card
        )
        strip.paste(canvas.resize((480, strip.height)), ((n - 1) * 480, 0))
    strip.save(out / "styles.jpg", quality=94)
    peak = sounds(
        rows, fps, out / "program.wav", p, opts.fx, out / "effects.wav", opts.mute
    )
    xmlfile(out, rows, rate, W, H, total)
    review(out, rows, fps)
    title_runs.titles(out, rows, rate, W, H, total)
    with av.open(str(out / "titles.mov")) as alpha:
        if alpha.streams.video[0].frames != total:
            raise ValueError("Alpha duration mismatch")
    ff(
        "-i",
        out / "picture.mp4",
        "-i",
        out / "titles.mov",
        "-i",
        out / "program.wav",
        "-i",
        out / "effects.wav",
        "-filter_complex",
        "[0:v]scale=1280:-2[base];[1:v]scale=1280:-2:flags=bilinear[title];[base][title]overlay=shortest=1[v];[2:a][3:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.85:level=0:latency=1[a]",
        "-map",
        "[v]",
        "-map",
        "[a]",
        "-c:v",
        *(
            ["h264_videotoolbox", "-allow_sw", "1", "-b:v", "4500k"]
            if os.getenv("DIRECTOR_HW") == "1"
            else [
                "libx264",
                "-crf",
                "18",
                "-preset",
                "ultrafast" if total > 20000 else "veryfast",
            ]
        ),
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        out / "preview.mp4",
    )
    with av.open(str(out / "preview.mp4")) as video:
        frames = video.streams.video[0].frames
        if frames != total:
            raise ValueError(f"Preview duration mismatch {frames}/{total}")
    report = {
        "frames": total,
        "rate": str(rate),
        "cues": len(rows),
        "vision": len(samples),
        "faces": sum(len(s["faces"]) for s in samples),
        "text": sum(len(s["text"]) for s in samples),
        "flags": sum(bool(r["check"]) for r in rows),
        "sounds": sum(r["sound"] != "off" for r in rows),
        "fxPeak": round(peak, 2),
    }
    dump(out / "qc.json", report)
    print(report)


def load_edit(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return [
            {
                "start": int(r["start"]),
                "end": int(r["end"]),
                "text": r["text"].removeprefix("'").strip(),
                "kind": r["kind"],
                "design": r["design"],
                "sound": r["sound"],
            }
            for r in csv.DictReader(f)
        ]


def correct(rows, terms):
    if not isinstance(terms, dict) or not all(
        isinstance(k, str) and k.strip() and isinstance(v, str) and v.strip()
        for k, v in terms.items()
    ):
        raise ValueError("Check term dictionary")
    if not terms:
        return
    pattern = re.compile("|".join(map(re.escape, sorted(terms, key=len, reverse=True))))
    for row in rows:
        text = pattern.sub(lambda match: terms[match[0]], row["text"])
        if text != row["text"]:
            row["text"] = text
            row["check"] = (row.get("check", "") + " terms").strip()


def align_tail(out, total, rate):
    path = out / "program.wav"
    with wave.open(str(path)) as f:
        target = math.ceil(total * SR / rate)
        delta = target - f.getnframes()
        if abs(delta) > min(round(0.1 * SR), round(2 * SR / rate)):
            raise ValueError("Check A/V duration")
        if not delta:
            return
        with wave.open(str(out / "aligned.wav"), "wb") as dest:
            dest.setparams(f.getparams())
            left = target
            while left:
                size = min(left, SR)
                dest.writeframesraw(
                    f.readframes(size).ljust(
                        size * f.getnchannels() * f.getsampwidth(), b"\0"
                    )
                )
                left -= size
    (out / "aligned.wav").replace(path)
    dump(out / "tail.json", {"samplesAdded": delta})


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("target", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ref", help="analysis.json, direct URL or local video")
    parser.add_argument("--rhythm", type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--pdf", type=Path)
    parser.add_argument("--page", type=int, default=0)
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--seconds", type=float, default=60)
    parser.add_argument("--design", type=int, choices=[1, 2, 3, 4, 5])
    parser.add_argument("--exclude", type=float, nargs=4, action="append", default=[])
    parser.add_argument("--model", type=Path, default=os.getenv("MODEL"))
    parser.add_argument("--edit", type=Path)
    parser.add_argument("--fx", type=Path)
    parser.add_argument("--voice", type=Path)
    parser.add_argument("--relisten", action="store_true")
    parser.add_argument("--music", type=Path)
    parser.add_argument("--styles", type=Path)
    parser.add_argument(
        "--genre", choices=["documentary", "variety", "interview"], default="variety"
    )
    parser.add_argument("--roster", type=Path)
    parser.add_argument("--conform", action="store_true")
    parser.add_argument("--review-styles", type=Path)
    parser.add_argument("--roughcut", action="store_true")
    parser.add_argument("--mute", action="store_true")
    parser.add_argument("--terms", type=Path)
    parser.add_argument("--library", type=Path)
    parser.add_argument("--approved", type=Path)
    parser.add_argument("--bank", type=Path)
    parser.add_argument(
        "--draft-model", type=Path, default=os.getenv("DIRECTOR_DRAFT_MODEL")
    )
    parser.add_argument("--ambience", type=Path)
    opts = parser.parse_args()
    if opts.conform and (not opts.voice or opts.edit):
        parser.error("Conform needs separate voice and fresh transcription")
    if opts.ambience and not opts.music:
        parser.error("Use isolated dialogue and music with ambience")
    if opts.music and not opts.voice:
        parser.error("Music requires separate dialogue")
    if (opts.profile or opts.library) and opts.ref or (opts.library and opts.profile):
        parser.error("Use profile or reference/PDF separately")
    if not opts.target.is_file() or not (
        0 < opts.seconds <= 7200 and 0 <= opts.start < 86400
    ):
        parser.error("Check target or range (1–7200 seconds)")
    if not opts.edit and not (opts.model and opts.model.is_dir()):
        parser.error("Provide a local MLX Whisper model")
    os.umask(0o077)
    import Doctor

    out = opts.output.resolve()
    Doctor.media(opts.target, opts.voice, opts.music, opts.seconds, out, opts.start)
    out.mkdir(mode=0o700)
    if opts.library:
        p = direction.library(opts.library)
    elif opts.profile:
        p = read(opts.profile)
    else:
        if opts.ref and opts.ref.endswith(".json"):
            data = read(Path(opts.ref))
        elif opts.ref:
            run(HERE / "director", opts.ref, out / "reference", 0, 120, 0.5)
            data = read(out / "reference/analysis.json")
        else:
            data = {"cues": [], "hits": [], "start": 0, "end": 6}
        p = profile(data, opts.pdf)
    if opts.pdf and (opts.library or opts.profile):
        book = profile({"cues": [], "hits": [], "start": 0, "end": 6}, opts.pdf)
        p.update(layout=book["layout"], pages=book["pages"])
    if opts.pdf:
        p["brief"] = editorial.guide(opts.pdf)
    if opts.styles and not opts.pdf:
        p["bankStyle"] = read(opts.styles)
    if opts.pdf:
        p.pop("bankStyle", None)
    dump(out / "profile.json", p)
    if p.get("director") and not opts.voice:
        print("Personal profile: effects disabled without a separate speech stem.")
        opts.mute = True
    if opts.voice and not opts.voice.is_file():
        raise ValueError("Voice stem missing")
    src = opts.target.resolve()
    with av.open(str(src)) as movie:
        video = movie.streams.video[0]
        native = float(video.average_rate)
        if video.duration:
            opts.seconds = min(
                opts.seconds, float(video.duration * video.time_base) - opts.start
            )
            if opts.seconds <= 0:
                raise ValueError("Start after source end")
        if not movie.streams.audio and not opts.voice:
            raise ValueError("Program audio required")
    rate = min(
        map(
            Fraction,
            ["24", "24000/1001", "25", "30", "30000/1001", "50", "60", "60000/1001"],
        ),
        key=lambda r: abs(float(r) - native),
    )
    ff(
        "-ss",
        opts.start,
        "-t",
        opts.seconds,
        "-i",
        src,
        "-map",
        "0:v:0",
        "-vf",
        f"fps={rate},scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
        "-pix_fmt",
        "yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        15,
        "-t",
        opts.seconds,
        out / "picture.mp4",
        *(
            []
            if opts.voice
            else [
                "-map",
                "0:a:0",
                "-ac",
                2,
                "-ar",
                SR,
                "-c:a",
                "pcm_s16le",
                out / "program.wav",
            ]
        ),
    )
    with av.open(str(out / "picture.mp4")) as movie:
        total = movie.streams.video[0].frames
    if opts.conform:
        import conform

        result = conform.prepare(src, opts.voice, out, opts.start, opts.seconds)
        if result["guideFrames"]:
            if opts.music:
                raise ValueError(
                    "Guide fallback contains mixed audio. Remove music for review."
                )
            opts.mute = True
    elif opts.voice:
        ff(
            "-ss",
            opts.start,
            "-t",
            opts.seconds,
            "-i",
            opts.voice,
            "-map",
            "0:a:0",
            "-ar",
            SR,
            "-ac",
            2,
            "-c:a",
            "pcm_s16le",
            out / "program.wav",
        )
    align_tail(out, total, rate)
    if total / float(rate) > 600:
        run(HERE / "guard-video", out / "picture.mp4", out / "faces.json", "fast")
        run(HERE / "director", out / "picture.mp4", out / "scan", 0, opts.seconds, 1)
        join_scan(out, read(out / "scan/analysis.json"), read(out / "faces.json"))
    else:
        run(HERE / "guard-video", out / "picture.mp4", out / "vision.json")
    if opts.edit:
        rows = load_edit(opts.edit)
    else:
        words = transcribe(out / "program.wav", opts.model)
        dump(out / "words.json", words)
        rows = timeline(words, float(rate), total)
        dump(out / "precision.json", production.refine(rows, words, float(rate), total))
        dump(out / "corrections.json", broadcast.apply(rows, p.get("policy", {})))
    if opts.terms:
        book = read(opts.terms)
        if isinstance(book, dict) and book.get("version") == 3:
            dump(out / "changes.json", editorial.glossary(rows, book))
        else:
            correct(rows, book)
    if not rows:
        raise ValueError("No speech cues")
    if opts.review_styles:
        p["reviewStyles"] = read(opts.review_styles)
    if opts.rhythm:
        p["rhythm"] = read(opts.rhythm)
    finish(out, rows, p, rate, total, opts)
    if opts.ambience:
        ff(
            "-ss",
            opts.start,
            "-t",
            total / float(rate),
            "-i",
            opts.ambience,
            "-ac",
            2,
            "-ar",
            48000,
            "-c:a",
            "pcm_s16le",
            out / "ambience.wav",
        )
    if opts.music or opts.roughcut:
        soundstage.prepare(out, opts.music, opts.start, total / float(rate))
    if not opts.edit and opts.relisten:
        import relisten

        relisten.run(out, opts.model)
    if not opts.edit and opts.draft_model and read(out / "suggestions.json"):
        import sys

        result = subprocess.run(
            [
                os.getenv("DIRECTOR_DRAFT_PYTHON", sys.executable),
                str(HERE / "draft.py"),
                str(out / "suggestions.json"),
                str(opts.draft_model),
                str(out / "drafts.jsonl"),
            ],
            check=False,
        )
        if result.returncode:
            print("Optional drafts unavailable. Main package is ready.")


def join_scan(out, scan, faces):
    if not faces or not scan["samples"]:
        raise ValueError("Empty program scan")
    for sample in faces:
        t = sample["t"]
        sample.update(
            coarse=True,
            text=[
                [c[k] for k in ("x", "y", "w", "h")]
                for c in scan["cues"]
                if c["start"] - 0.5 <= t <= c["end"] + 0.25
            ],
        )
    dump(out / "vision.json", faces)


def finish(out, rows, p, rate, total, opts):
    if (
        getattr(opts, "roughcut", False)
        and not opts.edit
        and not getattr(opts, "roster", None)
        and not (out / "roster.json").exists()
    ):
        import roughcut

        rows[:] = roughcut.split_long(rows, read(out / "words.json"), float(rate))
    if opts.bank:
        direction.index(opts.bank, out / "bank")
        opts.fx = out / "bank"
    if not opts.edit:
        suggestions = direction.choose(
            rows, p, load_edit(opts.approved) if opts.approved else []
        )
        if p.get("director"):
            log = personal.apply(
                rows, p, suggestions, bool(opts.approved or opts.design)
            )
            dump(out / "decisions.json", log)
            import beats
            import intent

            scene = (
                read(out / "cuts.json")
                if (out / "cuts.json").is_file()
                else beats.cuts(out / "picture.mp4")
            )
            dump(out / "cuts.json", scene)
            env = beats.envelope(out / "program.wav")
            events = intent.plan(
                rows,
                p,
                read(out / "vision.json"),
                env,
                scene,
                float(rate),
                suggestions,
                bool(opts.approved or opts.design),
            )
            editorial.landmarks(env, events)
            editorial.proposals(suggestions, events)
            if p.get("show"):
                production.propose(suggestions, p, p.get("votes", {}))
                production.shortlist(events, p)
            dump(out / "intent.json", events)
        dump(out / "suggestions.json", suggestions)
        (out / "situations.srt").write_text(
            "".join(
                f"{i}\n{clock(r['start'], float(rate))} --> {clock(r['end'], float(rate))}\n{r['suggestion']}\n\n"
                for i, r in enumerate(suggestions, 1)
            )
        )
    roster = read(opts.roster) if getattr(opts, "roster", None) else []
    if not roster and (out / "roster.json").exists():
        roster = read(out / "roster.json")
    if roster:
        dump(out / "roster.json", roster)
    labels = broadcast.turns(rows, pcm(out / "program.wav", 16000), float(rate), roster)
    ideas = broadcast.propose(
        rows, read(out / "vision.json"), labels, float(rate), p.get("policy", {})
    )
    import producer
    import rhythm

    producer.assign(
        rows, ideas, {} if opts.edit or opts.design else p.get("speakerStyles", {})
    )
    if getattr(opts, "roughcut", False) and not opts.edit:
        import supervisor

        supervisor.context(
            rows,
            ideas,
            read(out / "vision.json"),
            read(out / "cuts.json") if (out / "cuts.json").exists() else [],
            float(rate),
            p,
            locked=bool(opts.design or opts.approved),
        )
    dump(out / "direction.json", ideas)
    fx = soundstage.candidates(rows, ideas, float(rate), opts.fx)
    if p.get("rhythm"):
        alternative = rhythm.select(
            rows, ideas, float(rate), p["rhythm"], len(fx), opts.fx
        )
        producer.curate(opts.fx, alternative)
        dump(out / "experimental-timing.json", alternative)
    if (out / "words.json").exists():
        import spotting

        dump(out / "speech-offsets.json", spotting.snap(fx, read(out / "words.json")))
    if getattr(opts, "roughcut", False) and not opts.edit:
        import roughcut

        fx = roughcut.export(
            out, rows, ideas, read(out / "words.json"), float(rate), p, opts.fx
        )
    dump(out / "auditions.json", fx)
    dump(out / "profile.json", p)
    render(out, rows, p, rate, 1920, 1080, total, opts)
    import supervisor

    supervisor.handoff(out, rows, ideas, float(rate))
    import writer

    writer.export(
        out,
        rows,
        ideas,
        read(out / "auditions.json"),
        float(rate),
        total,
        getattr(opts, "genre", "variety"),
    )
    verify(out, total, rows)
    import desk

    desk.export(out)
    producer.export(out)
    import treatment

    treatment.export(out)


def verify(out, total, rows):
    from urllib.parse import unquote, urlsplit

    root = ET.parse(out / "Director.xml")
    paths = root.findall(".//pathurl")
    assert_paths = [Path(unquote(urlsplit(x.text).path)) for x in paths]
    if len(paths) != len(rows) + 4 or not all(x.is_file() for x in assert_paths):
        raise ValueError("Missing XML media")
    with av.open(str(out / "preview.mp4")) as f:
        peak = max(float(np.abs(x.to_ndarray()).max()) for x in f.decode(audio=0))
    qc = read(out / "qc.json")
    qc.update(
        xmlFiles=len(paths),
        collisions=sum("collision" in r["check"] for r in rows),
        fast=sum("speed" in r["check"] for r in rows),
        previewPeak=round(db(np.array([peak])), 2),
    )
    dump(out / "qc.json", qc)
    dump(
        out / "ready.json",
        {
            "schema": 1,
            "frames": total,
            "rate": qc["rate"],
            "cues": len(rows),
            "director": 8,
            "graphics": [
                {"start": r["start"], "end": r["end"], "text": r["text"]} for r in rows
            ],
            "flags": [r["start"] for r in rows if r.get("check")],
            "sounds": qc["sounds"],
        },
    )


if __name__ == "__main__":
    main()

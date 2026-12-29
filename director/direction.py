"""Local style memory, context suggestions and short-effect indexing."""

import ctypes
import json
import re
import wave
from collections import Counter

import numpy as np


def structure(path):
    import pypdfium2 as pdf

    raw = pdf.raw
    result = []
    with pdf.PdfDocument(str(path)) as doc:
        for i in range(min(24, len(doc))):
            page = doc[i]
            w, h = page.get_size()
            nodes = []
            for obj in page.get_objects():
                if len(nodes) >= 500:
                    break
                if obj.type not in (1, 2, 3):
                    continue
                try:
                    x, y, r, t = obj.get_bounds()
                except pdf.PdfiumError:
                    continue
                item = {
                    "type": {1: "text", 2: "path", 3: "bitmap"}[obj.type],
                    "rect": [
                        round(v, 4)
                        for v in (x / w, 1 - t / h, (r - x) / w, (t - y) / h)
                    ],
                }
                if obj.type == 1:
                    font = obj.get_font()
                    item.update(
                        font=font.get_base_name(),
                        weight=font.get_weight(),
                        size=obj.get_font_size(),
                        mode=raw.FPDFTextObj_GetTextRenderMode(obj),
                    )
                width = ctypes.c_float()
                if raw.FPDFPageObj_GetStrokeWidth(obj, ctypes.byref(width)):
                    item["stroke"] = round(width.value, 3)
                for name, func in [
                    ("ink", raw.FPDFPageObj_GetFillColor),
                    ("outline", raw.FPDFPageObj_GetStrokeColor),
                ]:
                    channels = [ctypes.c_uint() for _ in range(4)]
                    if func(obj, *map(ctypes.byref, channels)):
                        item[name] = [c.value for c in channels]
                nodes.append(item)
            result.append(nodes)
            page.close()
    return result


def library(folder):
    profiles = [
        json.loads(path.read_text()) for path in sorted(folder.rglob("profile.json"))
    ]
    if not profiles:
        raise ValueError("No profiles")
    p = profiles[0].copy()
    for k in ("gap", "y"):
        p[k] = float(np.median([a[k] for a in profiles]))
    p["heights"] = {
        k: float(np.median([a["heights"][k] for a in profiles]))
        for k in ("lower", "display")
    }
    p["colors"] = [
        c for c, _ in Counter(c for a in profiles for c in a["colors"]).most_common(6)
    ]
    p["band"] = Counter(a["band"] for a in profiles).most_common(1)[0][0]
    p["sources"] = len(profiles)
    p["matched"] = sum(a["matched"] for a in profiles)
    return p


def choose(rows, p, approved):
    defaults = {"talk": 1, "focus": 3, "question": 2}
    if p.get("layout"):
        nodes = p["layout"][0]
        if any(n.get("mode") in (1, 2, 5, 6) for n in nodes):
            defaults["focus"] = 3
        if any(n["type"] == "path" and n["rect"][2] > 0.25 for n in nodes):
            defaults["talk"] = 2
    if approved:
        for k in defaults:
            counts = Counter(
                int(r["design"])
                for r in approved
                if r["kind"] == k and r["design"] in ("1", "2", "3", "4", "5")
            )
            if counts and max(counts.values()) >= 2:
                defaults[k] = counts.most_common(1)[0][0]
    p["preferred"] = defaults
    suggestions = []
    for i, r in enumerate(rows):
        text = r["text"]
        reason = ""
        if re.search(r"^(어머|우와|와[ !,.]|아니|뭐야|설마|세상에|헐|하하)", text):
            reason = "reaction"
        elif re.search(r"^(그런데|하지만|그러나|반대로|오히려|근데)", text):
            reason = "turn"
        elif (
            i
            and rows[i - 1]["kind"] == "question"
            and re.match(r"^(네|아니|그렇|맞|저는)", text)
        ):
            reason = "answer"
        if reason:
            if r["kind"] == "talk":
                r["kind"] = "focus"
            if not approved and not r.get("design"):
                r["design"] = 4 if reason == "turn" else 5
            suggestions.append(
                {
                    "start": r["start"],
                    "end": r["end"],
                    "reason": reason,
                    "quote": text,
                    "before": rows[i - 1]["text"] if i else "",
                    "after": rows[i + 1]["text"] if i + 1 < len(rows) else "",
                    "suggestion": {
                        "turn": "그런데…",
                        "reaction": "이 반응은?",
                        "answer": "대답은?",
                    }[reason],
                }
            )
    return suggestions


def index(folder, dest, limit=128):
    import av

    dest.mkdir()
    catalog = []
    for path in sorted(folder.rglob("*")):
        if len(catalog) >= limit:
            break
        if (
            path.suffix.lower() != ".wav"
            or path.name.startswith(".")
            or path.is_symlink()
        ):
            continue
        try:
            with av.open(str(path)) as sound:
                if not sound.duration or not 50000 <= sound.duration <= 2500000:
                    continue
                stream = sound.streams.audio[0]
                conv = av.AudioResampler(format="flt", layout="mono", rate=48000)
                x = np.concatenate(
                    [
                        f.to_ndarray().flatten()
                        for packet in sound.decode(stream)
                        for f in conv.resample(packet)
                    ]
                )
            peak = np.max(np.abs(x))
            if not np.isfinite(peak) or peak < 0.005:
                continue
            onset = np.flatnonzero(abs(x) > peak * 0.12)[0]
            x = x[max(0, onset - 120) :][:26400].copy()
            if len(x) < 2400:
                continue
            x[-1200:] *= np.linspace(1, 0, 1200)
            m = abs(np.fft.rfft(x)) ** 2
            hz = float(np.average(np.fft.rfftfreq(len(x), 1 / 48000), weights=m))
            catalog.append((hz, path.name, x))
        except (ValueError, IndexError, OSError, av.error.FFmpegError):
            continue
    catalog.sort(key=lambda c: c[0])
    rows = [
        {"file": name, "hz": round(hz), "ms": round(len(x) / 48)}
        for hz, name, x in catalog
    ]
    pool = []
    for i, (_, _, x) in enumerate(catalog):
        with wave.open(str(dest / f"hit-{i:03d}.wav"), "wb") as f:
            f.setparams((1, 2, 48000, 0, "NONE", ""))
            f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
        pool.append({"id": i, "hz": rows[i]["hz"], "ms": rows[i]["ms"]})
    (dest / "pool.json").write_text(json.dumps(pool))
    for band, goal in [("low", 350), ("mid", 1600), ("high", 4300)]:
        if not catalog:
            break
        i = min(range(len(catalog)), key=lambda i: abs(catalog[i][0] - goal))
        x = catalog[i][2]
        rows[i].setdefault("selected", []).append(band)
        with wave.open(str(dest / (band + ".wav")), "wb") as f:
            f.setparams((1, 2, 48000, 0, "NONE", ""))
            f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    (dest / "index.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    return len(rows)

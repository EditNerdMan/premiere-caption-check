"""Measure aggregate visual features. Input images and text stay outside the profile."""

import hashlib
import json
from collections import Counter
from pathlib import Path
from statistics import median

import numpy as np
from PIL import Image


def analyze(image):
    image.thumbnail((240, 135))
    a = np.array(image.convert("RGBA"))
    mask = a[..., 3] > 110
    if mask.mean() < 0.0004:
        return None
    transparent = mask.mean() < 0.88
    rgb = a[:, :, :3].astype(int)
    if not transparent:
        bg = np.median(np.vstack((rgb[0], rgb[-1])), axis=0)
        mask = np.max(abs(rgb - bg), axis=2) > 55
    if mask.sum() < 8:
        return None
    y, x = np.nonzero(mask)
    pixels = rgb[mask]
    chroma = pixels.max(1) - pixels.min(1)
    vivid = pixels[(chroma > 56) & (pixels.max(1) > 130)]
    accent = None
    if len(vivid) > 4:
        palette = (vivid // 32) * 32 + 16
        value = Counter(map(tuple, palette.tolist())).most_common(1)[0][0]
        accent = "#{:02x}{:02x}{:02x}".format(*value)
    box = [
        round(float(k), 4)
        for k in (
            np.median(x) / a.shape[1],
            np.median(y) / a.shape[0],
            (x.max() - x.min() + 1) / a.shape[1],
            (y.max() - y.min() + 1) / a.shape[0],
        )
    ]
    if (
        not transparent
        and box[3] > 0.9
        and box[2] > 0.9
        and len(np.unique((pixels // 32).dot([64, 8, 1]))) > 125
    ):
        return None
    return {
        "box": box,
        "accent": accent,
        "transparent": bool(transparent),
        "light": round(float((pixels.mean(1) > 200).mean()), 3),
    }


def artwork(path):
    if path.suffix.lower() in (".pdf", ".ai"):
        import pypdfium2 as pdf

        with pdf.PdfDocument(str(path)) as doc:
            for page in doc:
                bitmap = page.render(scale=min(1, 600 / max(page.get_size())))
                yield bitmap.to_pil().copy()
                bitmap.close()
                page.close()
    else:
        with Image.open(path) as img:
            if img.width * img.height > 50000000:
                raise ValueError("Oversize")
            yield img


def summarize(items):
    result = {}
    for group in ("lower", "display", "card"):
        rows = [v for v in items if v["role"] == group]
        if not rows:
            continue
        result[group] = {
            "count": len(rows),
            "palette": [
                key
                for key, _ in Counter(
                    v["accent"] for v in rows if v["accent"]
                ).most_common(6)
            ],
            "box": [round(median(r["box"][j] for r in rows), 4) for j in range(4)],
            "light": round(median(r["light"] for r in rows), 4),
        }
    return result


def collect(paths, log):
    stats = Counter()
    seen = set()
    items = []
    for path in paths:
        try:
            if path.stat().st_size > 160_000_000:
                raise ValueError("Large")
            h = hashlib.sha256()
            with path.open("rb") as f:
                for block in iter(lambda: f.read(1048576), b""):
                    h.update(block)
            k = h.hexdigest()
            if k in seen:
                stats["duplicate"] += 1
                continue
            seen.add(k)
            n = 0
            for page, im in enumerate(artwork(path)):
                feat = analyze(im)
                if not feat:
                    continue
                _, y, _w, height = feat["box"]
                role = (
                    "lower"
                    if y > 0.61 and height < 0.38
                    else "display"
                    if height < 0.56
                    else "card"
                )
                feat["role"] = role
                items.append(feat)
                n += 1
                print(json.dumps(dict(hash=k, page=page, **feat)), file=log)
            stats["used" if n else "blank_or_photo"] += 1
        except (
            OSError,
            ValueError,
            RuntimeError,
            Image.DecompressionBombError,
            IndexError,
            KeyError,
            SyntaxError,
        ) as exc:
            stats["unreadable"] += 1
            print(json.dumps({"error": type(exc).__name__}), file=log)
    return {"stats": dict(stats), "samples": len(items), "groups": summarize(items)}


def apply(profile, design):
    bank = profile.get("bankStyle", {}).get("groups", {})
    group = bank.get(
        "lower" if design in (1, 2) else "display" if design == 3 else "card"
    )
    if not group or group["count"] < 3:
        return profile
    result = dict(profile)
    colors = group["palette"]
    if colors:
        result.update(colors=[colors[(design - 1) % len(colors)]], pages=[])
        result["layers"] = {
            "shadow": 0.035 if group["light"] > 0.5 else 0.05,
            "outline": 0.06 if group["light"] > 0.5 else 0.045,
        }
    if design in (1, 2) and 0.65 < group["box"][1] < 0.9:
        result["y"] = group["box"][1]
    return result


if __name__ == "__main__":
    import os
    import sys

    os.umask(0o077)
    with Path(sys.argv[2]).open("x") as log:
        p = collect((Path(n) for n in json.loads(Path(sys.argv[1]).read_text())), log)
    with Path(sys.argv[3]).open("x") as f:
        json.dump(p, f, indent=2)

"""Opt-in local glossary, design brief, voice landmarks and review measurements."""

import re
import unicodedata as ud
from collections import Counter

import numpy as np


def glossary(rows, book):
    if not isinstance(book, dict) or book.get("version") != 3:
        raise ValueError("Glossary v3 required")
    substitutions = {}
    for section in ("terms", "places", "cast"):
        data = book.get(section, {})
        if not isinstance(data, dict):
            raise TypeError("Expected alias map")
        for a, b in data.items():
            if (
                not isinstance(a, str)
                or not isinstance(b, str)
                or not a.strip()
                or not b.strip()
                or "\n" in a + b
            ):
                raise ValueError("Invalid glossary entry")
            a = ud.normalize("NFC", a.strip())
            if a in substitutions:
                raise ValueError("Ambiguous alias")
            substitutions[a] = (b.strip(), section)
    result = []
    if not substitutions:
        return result
    pattern = re.compile(
        r"(?<!\w)("
        + "|".join(re.escape(k) for k in sorted(substitutions, key=len, reverse=True))
        + r")(?=(?:은|는|이|가|을|를|와|과|한테|에게|에서|에|도|랑|님|씨|의|님이랑|님이|씨가|이가|이는|야|아|한테도)?(?!\w))"
    )
    for r in rows:
        old = r["text"]
        changes = []

        def replace(m, changes=changes):
            to, kind = substitutions[m[0]]
            if to == m[0]:
                return m[0]
            auto = (
                kind != "cast"
                or bool(
                    re.match(
                        r"^(?:님|씨|한테|에게|이가|이는|야|랑)", m.string[m.end() :]
                    )
                )
                or m[0] in book.get("approvedNames", [])
            )
            changes.append([kind, m[0], to, auto])
            return to if auto else m[0]

        new = pattern.sub(replace, ud.normalize("NFC", old))
        if changes:
            r["text"] = new
            r["check"] = (r.get("check", "") + " terms").strip()
            result.append(
                {
                    "frame": r["start"],
                    "original": old,
                    "revised": new,
                    "changes": changes,
                }
            )
    return result


def guide(path):
    import pypdfium2 as pdf
    from PIL import Image

    from direction import structure

    layout = structure(path)
    templates = []
    with pdf.PdfDocument(str(path)) as doc:
        for i, nodes in enumerate(layout):
            page = doc[i]
            text = page.get_textpage().get_text_range()
            centered = bool(re.search(r"말\s*자막.{0,18}중앙", text))
            examples = [
                n
                for n in nodes
                if n["type"] == "bitmap" and n["rect"][2] > 0.28 and n["rect"][3] > 0.09
            ]
            if examples:
                image = (
                    page.render(scale=960 / max(page.get_size()))
                    .to_pil()
                    .convert("RGB")
                )
                for n in examples:
                    x, y, w, h = n["rect"]
                    crop = image.crop(
                        (
                            int(x * image.width),
                            int((y + h * 0.63) * image.height),
                            int((x + w) * image.width),
                            int((y + h * 0.94) * image.height),
                        )
                    )
                    arr = np.asarray(
                        crop.resize((320, 64), Image.Resampling.BILINEAR)
                    ).astype(int)
                    mask = (arr.max(2) > 205) & (arr.min(2) < 150)
                    c = Counter(
                        tuple(int(z // 24 * 24 + 12) for z in v) for v in arr[mask]
                    )
                    color = (
                        "#{:02x}{:02x}{:02x}".format(*c.most_common(1)[0][0])
                        if c
                        else None
                    )
                    templates.append(
                        {
                            "page": i + 1,
                            "center": centered,
                            "rect": n["rect"],
                            "accent": color,
                            "source": "image",
                        }
                    )
            else:
                for n in nodes:
                    if (
                        n.get("type") == "text"
                        and n["rect"][2] > 0.12
                        and n["rect"][1] > 0.5
                    ):
                        templates.append(
                            {
                                "page": i + 1,
                                "center": centered,
                                "rect": n["rect"],
                                "font": n.get("font"),
                                "stroke": n.get("stroke"),
                                "accent": "#{:02x}{:02x}{:02x}".format(*n["ink"][:3])
                                if n.get("ink")
                                else None,
                                "source": "vector",
                            }
                        )
    return {"center": any(t["center"] for t in templates), "templates": templates}


def template(p, row, design):
    b = p.get("brief", {})
    choices = b.get("templates", [])
    samples = [x for x in choices if x["center"]] or choices
    if not samples:
        return p
    ref = samples[(design - 1) % len(samples)]
    result = dict(p)
    if ref.get("accent"):
        result.update(colors=[ref["accent"]], pages=[])
    if ref.get("font"):
        from localfonts import installed

        if ref["font"] in installed():
            result["font"] = ref["font"]
    if ref["source"] == "vector":
        x, y, w, h = ref["rect"]
        result.update(x=x + w / 2, y=y + h / 2, heights={"lower": h, "display": h})
    if b.get("center") and row["kind"] == "talk":
        result["x"] = 0.5
    return result


def landmarks(env, events):
    # Repeated short energy bursts can be speech, applause or laughter.
    previous = -10
    for e in events:
        at = e["at"]
        i = round(at * 20)
        start = max(0, i - 6)
        part = np.array(env[start : i + 8])
        if len(part) < 4:
            continue
        rises = np.flatnonzero((np.diff(part) > 7) & (part[1:] > -38)) + 1
        pause = sum(part < -47) >= 5
        e["rhythm"] = "bursts" if len(rises) >= 2 else "pause" if pause else "steady"
        if (
            e["selected"]
            and len(rises)
            and (e["role"] in ("reaction", "answer", "focus") or pause)
        ):
            snap = min(((start + j) / 20 for j in rises), key=lambda t: abs(t - at))
            if abs(snap - at) <= 0.20 and snap - previous >= 2:
                e["at"] = round(float(snap), 4)
        if e["selected"]:
            previous = e["at"]


def proposals(ideas, events):
    bytime = {e["frame"]: e for e in events}
    for r in ideas:
        event = bytime[r["start"]]
        words = re.findall("[가-힣]{2,}", r["quote"])
        if not words:
            continue
        repeated = next(
            (w for w in words if len(w) >= 3 and w in r.get("before", "")), None
        )
        if repeated:
            r["suggestion"] = "(또 " + repeated + "?)"
        elif event["rhythm"] == "pause" and event["role"] == "answer":
            r["suggestion"] = "(잠시 뒤 나온 대답)"
        elif event["role"] == "turn":
            r["suggestion"] = "(그런데 여기서…)"
        elif (
            event["role"] == "reaction"
            and event["rhythm"] == "bursts"
            and "하하" in r["quote"]
        ):
            r["suggestion"] = "(웃음이 터졌다)"
        r["rhythm"] = event["rhythm"]

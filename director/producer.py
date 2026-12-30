"""Reviewable paper edit and local sound catalog. No inferred speaker names."""

import json
import re
from pathlib import Path

from rhythm import moment

LINES = {
    "turn": "반전을 앞둔 한마디",
    "laugh": "웃음이 터진 순간",
    "tension": "숨을 고르는 사이",
    "surprise": "뜻밖의 한마디",
    "question": "이어질 대답은?",
}


def assign(rows, ideas, policy):
    for row, label in zip(rows, ideas, strict=True):
        if label["frame"] != row["start"]:
            raise ValueError("Alignment")
        label["moment"] = moment(row["text"], label["role"])
        if label.get("confirmed") and not label.get("overlap"):
            style = policy.get(label["speaker"])
            if type(style) is int and 1 <= style <= 5:
                label["style"] = style
                row["design"] = style


def paper(rows, ideas, fps):
    for i, (r, l) in enumerate(zip(rows, ideas, strict=True)):
        if r["start"] != l["frame"]:
            raise ValueError("Alignment")
        tag = moment(r["text"], l["role"])
        pause = (rows[i + 1]["start"] - r["end"]) / fps if i + 1 < len(rows) else 0
        if r.get("check") or l.get("overlap") or "�" in r["text"]:
            continue
        if tag in LINES or pause >= 1.5:
            yield {
                "frame": r["start"],
                "quote": r["text"],
                "moment": tag,
                "suggestion": LINES.get(tag, ""),
                "holdSeconds": round(max(0, pause), 2),
                "preserveRoom": pause >= 1.5,
                "reviewOnly": True,
            }


def curate(bank, cues):
    if not bank or not (bank / "roles.json").is_file():
        return
    library = json.loads((bank / "roles.json").read_text())
    last = None
    for cue in cues:
        choices = []
        for name, info in library.items():
            if not re.fullmatch(r"hit-\d+\.wav", name):
                continue
            f = bank / name
            if (
                not f.is_file()
                or f.is_symlink()
                or cue["role"] not in info.get("roles", [])
            ):
                continue
            choices.append((name == last, info.get("band") != cue["band"], name))
        if choices:
            last = min(choices)[2]
            cue.update(file=last, selection="tag")


def export(folder):
    from fractions import Fraction

    import studio as s

    meta = s.read(folder / "ready.json")
    flags = set(meta["flags"])
    rows = [dict(r, check=r["start"] in flags) for r in meta["graphics"]]
    items = list(
        paper(rows, s.read(folder / "direction.json"), float(Fraction(meta["rate"])))
    )
    s.dump(folder / "paper.json", items)
    return items


def inventory(path):
    ext = path.suffix.lower()
    if ext == ".mogrt":
        from zipfile import ZipFile

        with ZipFile(path) as z:
            if z.getinfo("definition.json").file_size > 4000000:
                raise ValueError("Oversized template")
            d = json.loads(z.read("definition.json"))
        return {
            "kind": "mogrt",
            "controls": [
                {
                    "type": c.get("type"),
                    "names": [
                        v.get("str") for v in c.get("uiName", {}).get("strDB", [])
                    ],
                }
                for c in d.get("clientControls", [])
            ],
        }
    if ext == ".psd":
        from PIL import Image

        with Image.open(path) as im:
            return {
                "kind": "psd",
                "size": im.size,
                "layers": [{"name": x[0], "box": x[-2]} for x in im.layers],
            }
    if ext == ".pdf":
        import pypdfium2 as pdf

        with pdf.PdfDocument(str(path)) as doc:
            return {
                "kind": "pdf",
                "pages": [
                    {
                        "size": doc[i].get_size(),
                        "objects": sum(1 for _ in doc[i].get_objects()),
                    }
                    for i in range(len(doc))
                ],
            }
    raise ValueError("Use PDF, PSD or MOGRT")


if __name__ == "__main__":
    import os
    import sys

    os.umask(0o077)
    with open(sys.argv[2], "x") as f:
        json.dump(inventory(Path(sys.argv[1])), f, ensure_ascii=False, indent=2)

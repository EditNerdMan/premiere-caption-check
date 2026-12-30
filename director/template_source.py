"""Local-only preservation of original motion templates. Never execute their payload."""

import hashlib
import io
import json
import zipfile
from pathlib import Path

LIMIT = 256 * 1024 * 1024


def read_asset(archive, key):
    if archive.namelist().count(key) != 1 or archive.getinfo(key).file_size > LIMIT:
        raise ValueError("ambiguous or oversized member")
    return archive.read(key)


def preserve(path, folder):
    path = Path(path)
    if path.stat().st_size > LIMIT:
        raise ValueError("template too large")
    raw = path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as outer:
        meta = json.loads(read_asset(outer, "definition.json").decode("utf-8-sig"))
        targets = [
            n
            for n in outer.namelist()
            if n in ("project.prgraphic", "project.aegraphic")
        ]
        if len(targets) != 1:
            raise ValueError("expected a single source")
        with zipfile.ZipFile(io.BytesIO(read_asset(outer, targets[0]))) as nested:
            ext = ".prproj" if targets[0] == "project.prgraphic" else ".aep"
            members = [n for n in nested.namelist() if n.lower().endswith(ext)]
            if len(members) != 1:
                raise ValueError("ambiguous native source")
            project = read_asset(nested, members[0])
            if not project or not project.startswith((b"\x1f\x8b", b"<?xml", b"RIFX")):
                raise ValueError("unknown project signature")
            dependencies = len(nested.namelist()) - 1
    folder = Path(folder)
    folder.mkdir(mode=0o700)
    sums = {}
    for name, value in [("Template.mogrt", raw), ("Native" + ext, project)]:
        dest = folder / name
        with dest.open("xb") as out:
            out.write(value)
        if dest.read_bytes() != value:
            raise OSError("source changed")
        sums[name] = hashlib.sha256(value).hexdigest()
    return {
        "files": sums,
        "companions": dependencies,
        "controls": len(meta.get("clientControls") or []),
        "effects": meta.get("usedEffects"),
        "fonts": meta.get("usedFontsLocalized"),
        "render_verified": False,
    }

"""Recover native AE projects and relative footage from trusted local MOGRTs."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unicodedata
import zipfile


def unpack(source, target):
    target = Path(target)
    if target.exists():
        raise FileExistsError(target)
    with zipfile.ZipFile(source) as outer:
        items = [f for f in outer.infolist() if f.filename == "project.aegraphic"]
        if not items:
            return None
        if len(items) != 1 or items[0].file_size > 256 * 1024**2:
            raise ValueError("invalid AE payload")
        payload = outer.read(items[0])
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        entries = archive.infolist()
        if len(entries) > 4096 or sum(f.file_size for f in entries) > 512 * 1024**2:
            raise ValueError("archive limit")
        files = {}
        seen = set()
        for f in entries:
            name = f.filename.rstrip("/")
            key = unicodedata.normalize("NFC", name).casefold()
            if (any(x in ("", ".", "..") for x in name.split("/"))
                    or "\\" in name or ":" in name or key in seen
                    or (f.external_attr >> 16) & 0o170000 == 0o120000):
                raise ValueError("unsafe or duplicate entry")
            seen.add(key)
            if not f.is_dir():
                files[name] = f
        projects = [p for p in files if p.lower().endswith(".aep")]
        if not projects:
            raise ValueError("no native project")
        hashes = {}
        with tempfile.TemporaryDirectory(dir=target.parent) as temp:
            root = Path(temp) / "payload"
            for name, entry in files.items():
                data = archive.read(entry)
                if name in projects and (data[:4] != b"RIFX" or data[8:12] != b"Egg!"):
                    raise ValueError("unexpected project signature")
                dest = root / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                with dest.open("xb") as stream:
                    stream.write(data)
                hashes[name] = hashlib.sha256(data).hexdigest()
                if dest.read_bytes() != data:
                    raise IOError("copy mismatch")
            if target.exists():
                raise FileExistsError(target)
            os.rename(root, target)
        return {"projects": projects, "files": hashes}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    entries = json.loads(args.manifest.read_text())
    args.output.mkdir()
    report = {}
    for i, entry in enumerate(entries):
        row = unpack(entry["path"], args.output / str(i))
        if row:
            report[i] = row
    (args.output / "inventory.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(len(report), sum(len(r["files"]) for r in report.values()))

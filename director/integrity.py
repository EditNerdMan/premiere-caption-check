"""Seal a local review package or restore a verified copy into a new folder."""

import argparse
import hashlib
import json
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote, urlparse


def files(root):
    for path in root.rglob("*"):
        if path.is_symlink():
            raise ValueError("External link in package")
        if path.is_file() and path.name != ".DS_Store":
            with path.open("rb") as f:
                yield (
                    path.relative_to(root).as_posix(),
                    hashlib.file_digest(f, "sha256").hexdigest(),
                )


def validate(root):
    info = json.loads((root / "handoff.json").read_text())
    for name, count in [("Native.xml", 1), ("Director.xml", 2)]:
        doc = ET.parse(root / name)
        tracks = doc.findall(".//sequence/media/video/track")
        if (
            len(tracks) != count
            or len(doc.findall(".//sequence/media/audio/track")) != 3
        ):
            raise ValueError("Unexpected tracks")
        if count == 2 and len(tracks[1].findall("clipitem")) != info["captions"]:
            raise ValueError("Missing graphics")
        for url in doc.iter("pathurl"):
            path = Path(unquote(urlparse(url.text).path)).resolve()
            if not path.is_relative_to(root.resolve()) or not path.is_file():
                raise ValueError("External or missing media")
    if not (root / "captions.srt").stat().st_size:
        raise ValueError("Empty captions")


def seal(root, manifest):
    if manifest.resolve().is_relative_to(root.resolve()):
        raise ValueError("Keep manifest separate")
    validate(root)
    hashes = dict(files(root))
    with manifest.open("x") as f:
        json.dump(hashes, f, sort_keys=True)
    return len(hashes)


def restore(root, manifest, dest):
    hashes = json.loads(manifest.read_text())
    if dest.exists() or dest.resolve().is_relative_to(root.resolve()):
        raise ValueError("Choose a new sibling directory")
    if hashes != dict(files(root)):
        raise ValueError("Source changed")
    validate(root)
    shutil.copytree(root, dest, symlinks=True)
    if hashes != dict(files(dest)):
        raise ValueError("Copy changed")
    for name in ["Native.xml", "Director.xml"]:
        doc = ET.parse(dest / name)
        for url in doc.iter("pathurl"):
            path = (
                Path(unquote(urlparse(url.text).path))
                .resolve()
                .relative_to(root.resolve())
            )
            url.text = (
                (dest.resolve() / path)
                .as_uri()
                .replace("file:///", "file://localhost/", 1)
            )
        doc.write(dest / name, encoding="utf-8", xml_declaration=True)
    validate(dest)
    return len(hashes)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("--restore", type=Path)
    a = p.parse_args()
    print(
        restore(a.root, a.manifest, a.restore)
        if a.restore
        else seal(a.root, a.manifest)
    )

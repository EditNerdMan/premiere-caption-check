"""Offline inventory of native Premiere components and lossless numbered artwork."""

import gzip
import hashlib
import re
from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET


def sequences(paths):
    groups = defaultdict(dict)
    for path in map(Path, paths):
        m = re.fullmatch(r"(.+)#(\d+)\.png", path.name, re.IGNORECASE)
        if not m:
            continue
        key = path.parent / m[1]
        n = int(m[2])
        if n in groups[key] and path != groups[key][n]:
            raise ValueError("ambiguous frame")
        groups[key][n] = path
    for name, files in groups.items():
        keys = sorted(files)
        yield {
            "name": str(name),
            "first": keys[0],
            "last": keys[-1],
            "continuous": keys[-1] - keys[0] + 1 == len(keys),
            "frames": [str(files[k]) for k in keys],
        }


def snapshot(group, dest):
    """Retain timing order, alpha and all original bytes. No invented missing frames."""
    from PIL import Image

    from scene_bank import restore, sha

    if not group["continuous"]:
        raise ValueError("Frame gap")
    dest = Path(dest)
    dest.mkdir()
    hashes = []
    size = None
    bounds = []
    for filename in group["frames"]:
        p = Path(filename)
        digest = sha(p)
        restore(p, dest / p.name, digest)
        hashes.append(digest)
        with Image.open(dest / p.name) as im:
            if size and size != im.size:
                raise ValueError("Mixed geometry")
            size = im.size
            bounds.append(im.convert("RGBA").getchannel("A").getbbox())
    return {
        "hashes": hashes,
        "alpha_bounds": bounds,
        "size": size,
        "distinct": len(set(hashes)),
    }


def _nodes(path):
    with gzip.open(path, "rb") as f:
        depth = 0
        for action, n in ET.iterparse(f, events=("start", "end")):
            if action == "start":
                depth += 1
            else:
                if depth == 2:
                    if n.get("ObjectID"):
                        yield n
                    n.clear()
                depth -= 1


def inventory(path, ids):
    """Index actual stack order and original component references; never rewrite XML."""
    wanted = set(map(str, ids))
    clips = {}
    chains = {}
    effects = {}
    params = {}
    for n in _nodes(path):
        i = n.get("ObjectID")
        if i in wanted and n.tag == "VideoClipTrackItem":
            c = n.find("./ClipTrackItem/ComponentOwner/Components")
            if c is not None:
                clips[i] = c.get("ObjectRef")
        elif n.tag == "VideoComponentChain":
            chains[i] = [
                e.get("ObjectRef")
                for e in n.findall("./ComponentChain/Components/Component")
            ]
        elif n.find(".//Params/Param") is not None:
            effects[i] = (
                n.findtext("MatchName") or n.findtext("FilterMatchName") or n.tag,
                [p.get("ObjectRef") for p in n.findall(".//Params/Param")],
            )
        elif "Param" in n.tag:
            raw = ET.tostring(n, encoding="utf-8")
            params[i] = {
                "id": i,
                "varying": n.findtext(".//IsTimeVarying") == "true",
                "keys": len(n.findall(".//Keyframe"))
                + len(
                    [x for x in (n.findtext("Keyframes") or "").split(";") if x.strip()]
                ),
                "animation": n.findtext("Keyframes") or "",
                "parameter": n.findtext("Name") or "",
                "digest": hashlib.sha256(raw).hexdigest(),
            }
    out = {}
    for i, chain in clips.items():
        layers = []
        missing = []
        if chain not in chains:
            missing.append(chain)
        for key in chains.get(chain, []):
            if key not in effects:
                missing.append(key)
                continue
            name, refs = effects[key]
            missing.extend(r for r in refs if r not in params)
            layers.append(
                {
                    "component": key,
                    "name": name,
                    "params": [params[r] for r in refs if r in params],
                }
            )
        out[i] = {"chain": chain, "layers": layers, "missing": missing}
    return out


def archive(source, ids, dest, expected):
    """Bundle a byte-identical project with a portable index of native layer animation."""
    import json

    from scene_bank import restore

    dest = Path(dest)
    dest.mkdir()
    project = dest / "Native.prproj"
    restore(source, project, expected)
    ids = set(map(str, ids))
    result = inventory(project, ids)
    unknown = sorted(ids - set(result))
    (dest / "stack.json").write_text(
        json.dumps(
            {"source_digest": expected, "missing": unknown, "graphics": result},
            ensure_ascii=False,
        )
    )
    return result


if __name__ == "__main__":
    import argparse
    import json
    import os

    os.umask(0o077)
    p = argparse.ArgumentParser()
    p.add_argument("project")
    p.add_argument("extraction")
    p.add_argument("dest")
    args = p.parse_args()
    data = json.loads(Path(args.extraction).read_text())
    archive(
        args.project,
        [r["id"] for r in data["titles"]],
        args.dest,
        data["source_digest"],
    )

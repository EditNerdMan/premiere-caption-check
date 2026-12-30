"""Create review-only variable-length text variants. Keep external originals untouched."""

import base64
import gzip
import io
import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from template_source import LIMIT, read_asset


def repack(data, changed):
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as zin, zipfile.ZipFile(out, "w") as zout:
        if sum(i.file_size for i in zin.infolist()) > LIMIT:
            raise ValueError("large archive")
        for i in zin.infolist():
            payload = read_asset(zin, i.filename)
            zout.writestr(i, changed.get(i.filename, payload))
    return out.getvalue()


def refs(y, pos):
    for start in range(12, pos, 4):
        vt = start - int.from_bytes(y[start : start + 4], "little", signed=True)
        if not 12 <= vt < len(y) - 4:
            continue
        size = int.from_bytes(y[vt : vt + 2], "little")
        obj = int.from_bytes(y[vt + 2 : vt + 4], "little")
        if (
            vt + size > len(y)
            or not 4 <= size <= 256
            or size % 2
            or not 4 <= obj <= len(y) - start
        ):
            continue
        for i in range(vt + 4, vt + size, 2):
            off = int.from_bytes(y[i : i + 2], "little")
            if not 4 <= off <= obj - 4:
                continue
            at = off + start
            if at + int.from_bytes(y[at : at + 4], "little") == pos:
                yield (at, start, vt, (i - vt) // 2)


def resize(raw, buf, pos, b, val):
    """Relocate one unique text run. All existing style and motion offsets stay put."""
    if len(raw) % 4 or int.from_bytes(raw[:4], "little") != len(raw) - 12:
        raise ValueError("unsupported size header")
    fields = [
        p
        for p, base, vt, i in refs(raw, pos)
        if i == 2 and p == base + 4 and p % 4 == 0
    ]
    if len(fields) != 1:
        raise ValueError("missing or ambiguous style-run reference")
    field = fields[0]
    payload = val.encode()
    buf[field : field + 4] = (len(buf) - field).to_bytes(4, "little")
    buf[pos + 4 : pos + 4 + len(b)] = bytes(len(b))
    buf.extend(len(payload).to_bytes(4, "little") + payload + b"\0")
    buf.extend(bytes((-len(buf)) % 4))
    buf[:4] = (len(buf) - 12).to_bytes(4, "little")


def patch_project(payload, edits):
    with gzip.GzipFile(fileobj=io.BytesIO(payload)) as f:
        xml = f.read(LIMIT + 1)
    if len(xml) > LIMIT:
        raise ValueError("large project")
    if (
        not isinstance(edits, dict)
        or not edits
        or len(edits) > 32
        or any(
            not isinstance(x, str) or not isinstance(y, str) for x, y in edits.items()
        )
    ):
        raise ValueError("invalid text mapping")
    hits = dict.fromkeys(edits, 0)
    for before, after in edits.items():
        if (
            not before
            or before == after
            or not after.strip()
            or len(after) > 256
            or not all(
                c in "\r\n" or c.isprintable() and ord(c) <= 65535
                for c in before + after
            )
            or re.findall(r"[\r\n]", before) != re.findall(r"[\r\n]", after)
        ):
            raise ValueError("unsupported run or changed line breaks")

    def replace(m):
        raw = base64.b64decode(m[2])
        if raw[8:12] != b'D3"\x11':
            return m[0]
        buf = bytearray(raw)
        for key, val in edits.items():
            b = key.encode()
            for pos in range(12, len(raw) - 4 - len(b), 4):
                if (
                    raw[pos : pos + 4] == len(b).to_bytes(4, "little")
                    and raw[pos + 4 : pos + 5 + len(b)] == b + b"\0"
                ):
                    if len(b) == len(val.encode()):
                        buf[pos + 4 : pos + 4 + len(b)] = val.encode()
                    else:
                        resize(raw, buf, pos, b, val)
                    hits[key] += 1
        if buf == raw:
            return m[0]
        return m[1] + base64.b64encode(buf) + m[3]

    result = re.sub(
        rb'(<StartKeyframeValue [^>]*Encoding="base64"[^>]*>)(.*?)(</StartKeyframeValue>)',
        replace,
        xml,
        flags=re.DOTALL,
    )
    if not edits or any(n != 1 for n in hits.values()):
        raise ValueError("missing or ambiguous text run")
    ET.fromstring(result)
    return gzip.compress(result, mtime=0)


def variant(path, dest, edits):
    path = Path(path)
    if path.stat().st_size > LIMIT:
        raise ValueError("large archive")
    src = path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(src)) as f:
        meta = json.loads(read_asset(f, "definition.json").decode("utf-8-sig"))
        if meta["authorApp"] != "ppro":
            raise ValueError("requires matching AE host")
        data = read_asset(f, "project.prgraphic")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = [n for n in z.namelist() if n.endswith(".prproj")]
        if len(names) != 1:
            raise ValueError("ambiguous project")
        name = names[0]
        project = patch_project(read_asset(z, name), edits)
    for field in meta["clientControls"]:
        if field["type"] == 6:
            for item in field["value"]["strDB"]:
                item["str"] = re.sub(
                    "|".join(map(re.escape, sorted(edits, key=len, reverse=True))),
                    lambda m: edits[m[0]],
                    item["str"],
                )
    packed = repack(
        src,
        {
            "project.prgraphic": repack(data, {name: project}),
            "definition.json": json.dumps(meta, ensure_ascii=False).encode(),
        },
    )
    with Path(dest).open("xb") as f:
        f.write(packed)
    return len(edits)


def prepare(entries, folder):
    """Build a local handoff for the host. Never imply that export means placement."""
    root = Path(folder)
    root.mkdir(mode=0o700)
    report = []
    for index, item in enumerate(entries):
        row = {"index": index, "render_verified": False}
        try:
            path = Path(item["path"])
            if path.stat().st_size > LIMIT:
                raise ValueError("large archive")
            with zipfile.ZipFile(path) as z:
                meta = json.loads(read_asset(z, "definition.json").decode("utf-8-sig"))
            row["host"] = meta["authorApp"]
            row["controls"] = [
                field["id"] for field in meta["clientControls"] if field["type"] == 6
            ]
            if row["host"] == "aefx":
                row["status"] = "requires AE host and property readback"
            else:
                output = root / f"graphic-{index:04}.mogrt"
                row["changed"] = variant(path, output, item["edits"])
                row["output"] = output.name
                row["status"] = "review in Premiere"
        except (
            KeyError,
            ValueError,
            TypeError,
            OSError,
            zipfile.BadZipFile,
            ET.ParseError,
            EOFError,
        ) as error:
            row.update(status="hold", reason=type(error).__name__)
        report.append(row)
    (root / "handoff.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    return report


def route(rows, mapping, folder):
    """Only route reviewed text forms. Never guess layer identity from an index."""
    entries = []
    cues = []
    for row in rows:
        key = row["text"]
        if key not in mapping:
            continue
        item = mapping[key]
        if row["end"] <= row["start"] or row["start"] < 0:
            raise ValueError("invalid cue")
        entries.append({"path": item["path"], "edits": {item["run"]: key}})
        cues.append({"start": row["start"], "end": row["end"], "text": key})
    report = prepare(entries, folder)
    result = [
        dict(**cue, graphic=asset) for cue, asset in zip(cues, report, strict=True)
    ]
    (Path(folder) / "placements.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2)
    )
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("manifest")
    parser.add_argument("destination")
    args = parser.parse_args()
    prepare(json.loads(Path(args.manifest).read_text()), args.destination)

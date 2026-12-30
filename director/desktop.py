"""Desktop revision bridge. Source packages and previous exports are immutable."""

import csv
import os
import shutil
import sys
import time
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import production
import soundstage
import studio as s


def revise(src, changes, out, fx=None, render=False):
    start = time.monotonic()
    meta = s.read(src / "ready.json")
    rate = Fraction(meta["rate"])
    base = s.load_edit(src / "edit.csv")
    patch = s.read(changes)
    rows = patch["rows"]
    production.validate_edit(meta["graphics"], rows)
    production.validate_edit(base, rows)
    if any(a["text"] != b["original"] for a, b in zip(meta["graphics"], rows)):
        raise ValueError("Stale revision")
    with (src / "edit.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames
        data = list(reader)
    changed = 0
    subtitles = []
    for i, (a, b, r) in enumerate(zip(base, rows, data), 1):
        t = b["text"].strip()
        if (
            not t
            or any(c in t for c in "\r\n\0")
            or b["design"] not in range(1, 6)
            or b["sound"] not in ("off", "low", "mid", "high")
        ):
            raise ValueError(f"Invalid cue {i}")
        changed += int(
            (t, str(b["design"]), b["sound"])
            != (b["original"], a["design"], a["sound"])
        )
        r.update(
            text=("'" if t[0] in "=+-@'" else "") + t,
            design=b["design"],
            sound=b["sound"],
        )
        a.update(text=t, design=b["design"], sound=b["sound"], check=r["check"])
        subtitles.append(
            f"{i}\n{s.clock(a['start'], float(rate))} --> {s.clock(a['end'], float(rate))}\n{t}\n\n"
        )
    out.mkdir(mode=0o700)
    with (out / "revision.csv").open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(data)
    (out / "revision.srt").write_text("".join(subtitles), encoding="utf8")
    s.dump(
        out / "session.json",
        {
            "changed": changed,
            "editorSeconds": patch["seconds"],
            "exportSeconds": time.monotonic() - start,
            "mode": patch["mode"],
        },
    )
    if render:
        dest = out / "Program"
        dest.mkdir(mode=0o700)
        for name in (
            "picture.mp4",
            "program.wav",
            "vision.json",
            "intent.json",
            "cuts.json",
            "words.json",
            "roster.json",
            "music.wav",
            "ambience.wav",
        ):
            if (src / name).is_file():
                shutil.copy2(src / name, dest / name)
        if (dest / "intent.json").exists():
            events = s.read(dest / "intent.json")
            for e, a in zip(events, base, strict=True):
                if e["frame"] != a["start"]:
                    raise ValueError("Event mismatch")
                if e["selected"] and a["sound"] == e["band"]:
                    a["sound"] = "auto"
                else:
                    e.update(
                        selected=a["sound"] != "off",
                        band=a["sound"],
                        at=a["start"] / float(rate),
                    )
            s.dump(dest / "intent.json", events)
        s.finish(
            dest,
            base,
            s.read(src / "profile.json"),
            rate,
            meta["frames"],
            SimpleNamespace(
                bank=None,
                fx=fx,
                edit=True,
                approved=None,
                page=0,
                design=None,
                exclude=[],
                mute=False,
            ),
        )

        if (dest / "music.wav").exists():
            soundstage.prepare(dest, None, 0, 0)


def editor(folder):
    meta = s.read(folder / "ready.json")
    data = s.load_edit(folder / "edit.csv")
    production.validate_edit(meta["graphics"], data)
    alt = (
        {r["frame"]: r["alternative"] for r in s.read(folder / "alternatives.json")}
        if (folder / "alternatives.json").exists()
        else {}
    )
    suggestions = (
        {i["frame"]: i for i in s.read(folder / "direction.json")}
        if (folder / "direction.json").exists()
        else {}
    )
    flags = set(meta["flags"])
    for c, r in zip(meta["graphics"], data):
        c.update(
            speaker=suggestions.get(c["start"], {}).get("speaker"),
            situation=suggestions.get(c["start"], {}).get("situation"),
            proposal=suggestions.get(c["start"], {}).get("style"),
            alternative=alt.get(c["start"]),
            original=c["text"],
            design=int(r["design"]),
            sound=r["sound"],
            flag=c["start"] in flags,
            seconds=c["start"] / float(Fraction(meta["rate"])),
        )
    return meta["graphics"]


if __name__ == "__main__":
    import json

    os.umask(0o077)
    cmd, source, *args = sys.argv[1:]
    if cmd == "load":
        print(json.dumps(editor(Path(source)), ensure_ascii=False))
    elif cmd in ("save", "render"):
        path, output, *bank = args
        revise(
            Path(source),
            Path(path),
            Path(output),
            Path(bank[0]) if bank else None,
            cmd == "render",
        )
    else:
        raise ValueError("Unknown action")

"""Independent short window decoding for editor review. Never replaces dialogue."""

import argparse
import os
from fractions import Fraction
from pathlib import Path


def candidates(rows, pcm, rate, decode):
    for r in rows:
        if not set(r["flags"]).intersection(("listen", "decode", "foreign")):
            continue
        start = max(0, round((r["frame"] / rate - 0.18) * 16000))
        end = round((r["end"] / rate + 0.18) * 16000)
        result = decode(pcm[start:end]).strip()
        if result and "�" not in result and result != r["after"]:
            yield {
                "frame": r["frame"],
                "original": r["after"],
                "alternative": result,
                "reviewOnly": True,
            }


def run(src, model):
    import json

    import mlx_whisper

    import studio

    os.environ["HF_HUB_OFFLINE"] = "1"
    if not model.is_dir():
        raise ValueError("Local Whisper model required")

    def decode(clip):
        return mlx_whisper.transcribe(
            clip,
            path_or_hf_repo=str(model),
            language="ko",
            temperature=0.0,
            condition_on_previous_text=False,
            verbose=None,
        )["text"]

    meta = studio.read(src / "ready.json")
    ends = {r["start"]: r["end"] for r in meta["graphics"]}
    rows = [dict(r, end=ends[r["frame"]]) for r in studio.read(src / "precision.json")]
    voice = studio.pcm(src / "program.wav", 16000)
    data = list(candidates(rows, voice, float(Fraction(meta["rate"])), decode))
    with (src / "alternatives.json").open("x") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("model", type=Path, default=os.environ.get("MODEL"))
    a = parser.parse_args()
    run(a.folder, a.model)

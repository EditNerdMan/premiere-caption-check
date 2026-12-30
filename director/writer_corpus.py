"""Build opt-in writer datasets from reviewed lines. Never expand labels into fake examples."""

import json
import re
from pathlib import Path

from local_writer import prompt


def split(records, held_out):
    out = {"train": [], "valid": []}
    seen = set()
    for row in sorted(records, key=lambda q: str(q["episode"]) not in held_out):
        if row.get("approved") is not True or row.get("role") != "situation":
            continue
        key = lambda text: re.sub("[^가-힣0-9a-z]", "", text.lower())
        text = row["target"].strip()
        k = key(text)
        if len(k) < 3 or not key(row["line"]) or k in key(row["line"]) or k in seen:
            continue
        if re.search(r"@|https?://|\d{3}[- ]?\d{3,4}[- ]?\d{4}", text + row["line"]):
            continue
        name = "valid" if str(row["episode"]) in held_out else "train"
        out[name].append(
            {
                "prompt": prompt(
                    {
                        "signal": row.get("signal", "neutral"),
                        "line": row["line"],
                        "intent": row.get("intent", ""),
                    }
                ),
                "completion": text,
            }
        )
        seen.add(k)
    if not all(out.values()):
        raise ValueError("Provide disjoint approved training and validation examples")
    return out


def build(records, held_out, dest):
    grouped = split(records, held_out)
    dest = Path(dest)
    dest.mkdir(mode=0o700)
    for name, rows in grouped.items():
        with (dest / (name + ".jsonl")).open("x") as out:
            for r in rows:
                print(json.dumps(r, ensure_ascii=False), file=out)
    (dest / "targets.json").write_text(
        json.dumps([r["completion"] for r in grouped["train"]], ensure_ascii=False)
    )
    return {k: len(v) for k, v in grouped.items()}


if __name__ == "__main__":
    import argparse
    import os

    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("records")
    parser.add_argument("dest")
    parser.add_argument("--hold-out", nargs="+", required=True)
    args = parser.parse_args()
    print(
        build(json.loads(Path(args.records).read_text()), set(args.hold_out), args.dest)
    )

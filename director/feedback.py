"""Merge explicit before/after CSV votes. Never consume unapproved review exports."""

import hashlib
import json
import os
from pathlib import Path

import broadcast
from intent import feedback
from studio import load_edit, read


def update(src, before, approved, out):
    p = read(src)
    if not p.get("director"):
        raise ValueError("Paired profile required")
    a, b = load_edit(before), load_edit(approved)
    key = hashlib.sha256(json.dumps([a, b], sort_keys=True).encode()).hexdigest()
    seen = p.setdefault("batches", [])
    if key in seen:
        raise ValueError("Already applied")
    changes = feedback(a, b)
    if not changes and a == b:
        raise ValueError("No changes")
    broadcast.learn(a, b, p.setdefault("policy", {}))
    for k, values in changes.items():
        table = p.setdefault("feedback", {}).setdefault(k, {})
        for value, n in values.items():
            table[value] = table.get(value, 0) + n
    seen.append(key)
    with Path(out).open("x") as f:
        json.dump(p, f, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    import argparse

    os.umask(0o077)
    parser = argparse.ArgumentParser()
    for k in ["profile", "baseline", "approved", "output"]:
        parser.add_argument(k, type=Path)
    a = parser.parse_args()
    update(a.profile, a.baseline, a.approved, a.output)

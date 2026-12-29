"""Time an isolated correction operation, or compare paired human editing sessions."""

import argparse
import json
import math
from pathlib import Path
from statistics import median


def compare(rows):
    if not rows:
        raise ValueError("No paired measurements")
    ids = set()
    a = b = 0
    for r in rows:
        if (
            not r["id"]
            or r["id"] in ids
            or not r.get("sameDeliverable")
            or r.get("sameDeliverable") is not True
        ):
            raise ValueError("Pairing error")
        ids.add(r["id"])
        x, y = r["baselineSeconds"], r["assistedSeconds"]
        if not all(
            type(n) in (int, float) and math.isfinite(n) and n > 0 for n in [x, y]
        ):
            raise ValueError("Invalid duration")
        a += x
        b += y
    return {
        "pairs": len(rows),
        "baseline": a,
        "assisted": b,
        "savingPercent": round(100 * (a - b) / a, 2),
        "medianSecondsSaved": median(
            r["baselineSeconds"] - r["assistedSeconds"] for r in rows
        ),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("sessions", type=Path)
    print(
        json.dumps(compare(json.loads(p.parse_args().sessions.read_text())), indent=2)
    )

"""Peak-constrained static gain on a separate monitor copy."""

import math
from pathlib import Path


def gain(measured, target=-24, ceiling=-2):
    a, b = measured["integratedLUFS"], measured["truePeakDBTP"]
    if (
        not all(
            type(x) in (int, float) and math.isfinite(x)
            for x in (a, b, target, ceiling)
        )
        or a <= -70
        or not -35 <= target <= -12
        or not -9 <= ceiling <= -1
    ):
        raise ValueError("Verify levels and target")
    return math.floor(min(target - a, ceiling - b - 0.2, 10) * 100) / 100


def export(folder, target=-24, ceiling=-2):
    import soundstage
    import studio as s

    src = folder / "monitor.wav"
    before = soundstage.meter(src)
    amount = gain(before, target, ceiling)
    dst = folder / "levelled.wav"
    s.ff("-n", "-i", src, "-af", f"volume={amount}dB", "-c:a", "pcm_s24le", dst)
    after = soundstage.meter(dst)
    peak = after["truePeakDBTP"]
    loud = after["integratedLUFS"]
    ok = (
        peak is not None
        and peak <= ceiling
        and loud is not None
        and abs(loud - target) <= 0.5
    )
    s.dump(
        folder / "level.json",
        {
            "before": before,
            "after": after,
            "target": target,
            "ceiling": ceiling,
            "gain": amount,
            "withinTolerance": ok,
        },
    )
    return ok


if __name__ == "__main__":
    import os
    import sys

    os.umask(0o077)
    if not export(Path(sys.argv[1]), *map(float, sys.argv[2:])):
        raise SystemExit("Hold for mix review")

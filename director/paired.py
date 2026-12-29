"""Paired offline image measurements. Coordinates use a top-left origin."""

import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import av
import imageio_ffmpeg
import numpy as np


def frames(movie):
    v = movie.streams.video[0]
    fps = float(v.average_rate)
    step = round(fps / 2)
    low = ["-lowres", "2"] if v.cctx.name == "mpeg2video" else []
    args = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-nostdin",
        "-loglevel",
        "error",
        "-xerror",
        "-threads",
        "2",
        *low,
        "-i",
        movie.name,
        "-map",
        "0:v:0",
        "-filter_threads",
        "1",
        "-vf",
        f"select=not(mod(n\\,{step})),scale=384:216",
        "-fps_mode",
        "passthrough",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    ]
    proc = subprocess.Popen(args, stdout=subprocess.PIPE)
    try:
        index = 0
        while buf := proc.stdout.read(384 * 216 * 3):
            yield (
                index * step / fps,
                np.frombuffer(buf, dtype=np.uint8).reshape(216, 384, 3),
            )
            index += 1
        if proc.wait():
            raise ValueError("Cannot decode pair")
    finally:
        proc.stdout.close()
        if proc.poll() is None:
            proc.terminate()
            proc.wait()


def compare(a, b):
    diff = np.max(np.abs(a.astype(np.int16) - b), axis=2)
    # Exclude the corner bug, letterbox edges and isolated encoder noise.
    mask = diff > 43
    mask[:36, :118] = False
    mask[:6] = False
    mask[-6:] = False
    mask[:, :6] = False
    mask[:, -6:] = False
    count = int(mask.sum())
    if np.median(diff) > 12 or count > mask.size * 0.29:
        return {"state": "reject"}
    if count < 45:
        return {"state": "quiet"}
    ys = np.flatnonzero(mask.sum(1) > 5)
    if not len(ys):
        return {"state": "quiet"}
    groups = np.split(ys, np.where(np.diff(ys) > 4)[0] + 1)
    span = max(groups, key=lambda g: mask[g].sum())
    y = int(span[0])
    end = int(span[-1]) + 1
    yy, xx = np.where(mask[y:end])
    if len(xx) < 40:
        return {"state": "quiet"}
    x, r = np.percentile(xx, [2, 98])
    rgb = b[yy + y, xx]
    cols = rgb[(np.ptp(rgb, axis=1) > 52) & (rgb.max(axis=1) > 154)]
    accent = None
    if len(cols) > len(rgb) * 0.05:
        c = Counter(map(tuple, cols // 32)).most_common(1)[0][0]
        accent = "#" + "".join(f"{int(k) * 32 + 16:02x}" for k in c)
    return {
        "state": "layer",
        "y": (y + end) / 432,
        "h": (end - y) / 216,
        "x": float(x + r) / 768,
        "w": float(r - x) / 384,
        "color": accent,
        "light": round(float((rgb.min(axis=1) > 175).mean()), 3),
        "dark": round(float((rgb.max(axis=1) < 85).mean()), 3),
    }


def scan(clean, master):
    if Path(clean).samefile(master):
        raise ValueError("Choose two files")
    with av.open(str(clean)) as c, av.open(str(master)) as m:
        if not c.duration or not m.duration or abs(c.duration - m.duration) > 80000:
            raise ValueError("Duration mismatch")
        if c.streams.video[0].average_rate != m.streams.video[0].average_rate:
            raise ValueError("Frame rate mismatch")
        data = []
        for (t, a), (u, b) in zip(frames(c), frames(m), strict=True):
            if abs(t - u) > 0.015:
                raise ValueError("Keyframes not aligned")
            data.append(dict(t=t, **compare(a, b)))
        duration = c.duration / 1e6
        if (
            len(data) < 10
            or data[-1]["t"] < duration - 3
            or sum(r["state"] == "reject" for r in data) > 0.25 * len(data)
        ):
            raise ValueError("Unreliable pair")
        return {"duration": duration, "samples": data}


if __name__ == "__main__":
    result = scan(*sys.argv[1:3])
    with open(sys.argv[3], "x") as f:
        json.dump(result, f)
    print(Counter(r["state"] for r in result["samples"]))


def scan_cues(clean, master, project):
    """Decode the same mid-cue frame in both source files, including B-frames."""
    if Path(clean).samefile(master):
        raise ValueError("Same input")
    with av.open(str(clean)) as c, av.open(str(master)) as m:
        streams = [x.streams.video[0] for x in (c, m)]
        if any(
            not x.duration or abs(x.duration / 1e6 - project["duration"]) > 0.08
            for x in (c, m)
        ):
            raise ValueError("Check cut duration")
        if streams[0].average_rate != streams[1].average_rate:
            raise ValueError("Frame rates differ")
        fps = float(streams[0].average_rate)
        for s in streams:
            s.codec_context.thread_count = 2
        targets = sorted(
            {
                round((a + b) * fps / 2)
                for a, b, *_ in project["graphics"]
                if 0.2 <= b - a <= 20
            }
        )

        def frame(x, v, t):
            start = v.start_time or 0
            x.seek(round(t / v.time_base) + start, stream=v, backward=True)
            for f in x.decode(v):
                delta = (f.pts - start) * v.time_base - t
                if abs(delta) < 0.45 / fps:
                    return f.reformat(
                        width=384, height=216, format="rgb24"
                    ).to_ndarray()
                if delta > 0:
                    break
            return None

        data = []
        for n in targets:
            t = n / fps
            a, b = (frame(x, v, t) for x, v in zip([c, m], streams))
            if a is not None and b is not None:
                data.append(dict(t=t, **compare(a, b)))
        if len(data) < max(10, 0.85 * len(targets)) or sum(
            r["state"] == "reject" for r in data
        ) > 0.25 * len(data):
            raise ValueError("Unreliable cue alignment")
        return {"duration": c.duration / 1e6, "samples": data}

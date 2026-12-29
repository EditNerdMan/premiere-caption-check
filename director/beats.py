"""Scene boundaries and dialogue dynamics, sampled without a reference mix."""

import subprocess

import av
import imageio_ffmpeg
import numpy as np

from studio import pcm


def cuts(path):
    with av.open(str(path)) as src:
        low = ["-lowres", "2"] if src.streams.video[0].cctx.name == "mpeg2video" else []
    cmd = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-nostdin",
        "-loglevel",
        "error",
        "-threads",
        "3",
        *low,
        "-i",
        str(path),
        "-an",
        "-filter_threads",
        "1",
        "-vf",
        "fps=5,scale=64:36",
        "-pix_fmt",
        "gray",
        "-f",
        "rawvideo",
        "-",
    ]
    raw = subprocess.check_output(cmd)
    return boundaries(raw)


def boundaries(raw):
    f = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 2304).astype(np.int16)
    delta = np.abs(np.diff(f, axis=0)).mean(1)
    return [
        round((i + 1) / 5, 2)
        for i, v in enumerate(delta)
        if v > 23 and v > 1.7 * np.median(delta[max(i - 4, 0) : i + 5])
    ]


def envelope(path):
    x = pcm(path, 8000)
    return 10 * np.log10(
        np.mean(x[: len(x) // 400 * 400].reshape(-1, 400) ** 2, 1) + 1e-10
    )


def features(env, at, scene):
    i = max(0, min(len(env) - 1, round(at * 20)))
    before = np.median(env[max(0, i - 8) : i + 1])
    after = max(env[i : i + 7])
    near = min(
        (x for x in scene if abs(x - at) < 0.55),
        key=lambda x: abs(x - at),
        default=None,
    )
    return ("cut" if near is not None else "flow") + (
        "/attack" if after - before > 10 else "/pause" if after < -43 else "/steady"
    ), near

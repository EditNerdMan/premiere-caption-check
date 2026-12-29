"""Local measurements from aligned, isolated effect and speech stems."""

import numpy as np

from studio import pcm


def envelope(path, seconds):
    x = pcm(path, 16000)
    if abs(len(x) / 16000 - seconds) > 0.08:
        raise ValueError("Stem duration mismatch")
    blocks = x[: len(x) // 320 * 320].reshape(-1, 320)
    return x, 10 * np.log10(np.mean(blocks**2, axis=1) + 1e-10)


def measure(effect, speech, duration):
    x, env = envelope(effect, duration)
    _, voice = envelope(speech, duration)
    hits = []
    last = -30
    for j in np.flatnonzero(env > -45):
        if j - last < 14:
            continue
        base = float(np.median(env[max(0, j - 10) : j])) if j else -100
        if env[j] - base < 10:
            continue
        part = x[j * 320 : j * 320 + 3200]
        if len(part) < 640:
            continue
        spec = np.abs(np.fft.rfft(part * np.hanning(len(part)))) ** 2
        hz = float(np.average(np.fft.rfftfreq(len(part), 1 / 16000), weights=spec))
        hits.append(
            {
                "t": j / 50,
                "band": "low" if hz < 650 else "mid" if hz < 2200 else "high",
                "peak": round(float(20 * np.log10(np.max(np.abs(part)) + 1e-8)), 1),
            }
        )
        last = j
    return {
        "hits": hits,
        "voice": (voice > -42).astype(int).tolist(),
        "length": duration,
    }

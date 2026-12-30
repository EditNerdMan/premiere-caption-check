"""Local stereo monitor mix and conservative, uncommitted effect auditions."""

import wave
from contextlib import ExitStack
from pathlib import Path

import numpy as np

import studio


def candidates(rows, labels, fps, bank=None):
    from intent import soundfile

    prior = []
    out = []
    for i, (r, item) in enumerate(zip(rows, labels, strict=True)):
        if i + 1 >= len(rows):
            break
        gap = (rows[i + 1]["start"] - r["end"]) / fps
        at = r["end"] / fps + 0.04
        if (
            gap < 0.4
            or (out and at - out[-1]["at"] < 6)
            or "decode" in r.get("check", "")
        ):
            continue
        if item["role"] not in ("question", "reply", "reaction") and not r[
            "text"
        ].endswith(("!", "?")):
            continue
        role = item["role"]
        band = "high" if role == "question" else "mid"
        sound = soundfile(bank, band, role, prior)
        out.append(
            {
                "at": round(at, 4),
                "frame": r["start"],
                "band": band,
                "file": sound.name if sound and sound.is_file() else None,
                "reviewOnly": True,
            }
        )
    return out


def matches(proposed, hits, tolerance=0.25):
    times = sorted(r["at"] for r in proposed)
    ref = sorted(r["t"] for r in hits)
    i = j = n = 0
    while i < len(times) and j < len(ref):
        if abs(times[i] - ref[j]) <= tolerance:
            n += 1
            i += 1
            j += 1
        elif times[i] < ref[j]:
            i += 1
        else:
            j += 1
    return {"proposed": len(times), "reference": len(ref), "matched": n}


def mix(voice, music, effects, out, ambience=None, room_db=-12, cuts=()):
    """50 Hz sidechain follower with attack/release, common stereo peak guard."""
    with ExitStack() as stack:

        def read(p):
            f = stack.enter_context(wave.open(str(p), "rb"))
            if (f.getframerate(), f.getsampwidth()) != (
                48000,
                2,
            ) or f.getnchannels() not in (1, 2):
                raise ValueError("Use PCM16 mono or stereo at 48 kHz")
            return f

        v = read(voice)
        m = read(music) if music else None
        e = read(effects) if effects else None
        room = read(ambience) if ambience else None
        if not -60 <= room_db <= 0:
            raise ValueError("Ambient gain")
        if any(abs(v.getnframes() - x.getnframes()) > 4800 for x in [m, e, room] if x):
            raise ValueError("Check stem sync")
        handle = stack.enter_context(Path(out).open("xb"))
        dst = stack.enter_context(wave.open(handle, "wb"))
        dst.setparams((2, 2, 48000, 0, "NONE", "not compressed"))

        def block(f, n):
            if f is None:
                return 0.0
            x = (
                np.frombuffer(f.readframes(n), dtype="<i2")
                .astype(np.float32)
                .reshape(-1, f.getnchannels())
                / 32768
            )
            if len(x) < n:
                x = np.pad(x, ((0, n - len(x)), (0, 0)))
            return x

        total = v.getnframes()
        gain = 0.32
        peak = 0.0
        limited = ducked = 0
        near_cut = {round(t * 50) + j for t in cuts for j in range(-4, 10)}
        fx_gain = 1.0
        attenuated = 0
        for pos in range(0, total, 960):
            n = min(total - pos, 960)
            speech = block(v, n)
            bed = block(m, n)
            active = np.mean(speech**2) > 10**-4
            ducked += int(active)
            target = 0.095 if active else 0.32
            if m is not None:
                power = float(np.sqrt(np.mean(bed**2)))
                target = min(target, (0.014 if active else 0.055) / max(power, 1e-6))
                if pos // 960 in near_cut:
                    target *= 0.8
            end = gain + (target - gain) * (0.6 if gain > target else 0.045)
            effect = block(e, n)
            target_fx = 0.40 if active else 1.0
            next_gain = fx_gain + (target_fx - fx_gain) * (0.85 if active else 0.12)
            attenuated += int(active and np.max(np.abs(effect)) > 0.0001)
            x = (
                speech
                + bed * np.linspace(gain, end, n)[:, None]
                + effect * np.linspace(fx_gain, next_gain, n)[:, None]
            )
            fx_gain = next_gain
            if room:
                x = x + block(room, n) * 10 ** (room_db / 20)
            if x.shape[1] == 1:
                x = np.repeat(x, 2, axis=1)
            gain = end
            top = float(np.max(np.abs(x)))
            if top > 0.89:
                x *= 0.89 / top
                limited += 1
            peak = max(peak, float(np.max(np.abs(x))))
            dst.writeframesraw(np.rint(x * 32767).astype("<i2").tobytes())
        return {
            "frames": total,
            "peakDBFS": round(studio.db(np.array([peak])), 2),
            "duckedSeconds": round(ducked * 0.02, 2),
            "limitedBlocks": limited,
            "fxDuckedBlocks": attenuated,
        }


def meter(path):
    """Measure integrated loudness and true peak independently of sample peak."""
    import re
    import subprocess

    process = subprocess.run(
        [
            studio.FF,
            "-nostdin",
            "-hide_banner",
            "-nostats",
            "-i",
            str(path),
            "-filter_complex",
            "ebur128=peak=true:framelog=verbose",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    levels = {}
    for name, key in [
        ("I", "integratedLUFS"),
        ("LRA", "rangeLU"),
        ("Peak", "truePeakDBTP"),
    ]:
        matches = re.findall(
            r"^\s*" + name + r":\s+(-?\d+(?:\.\d+)?)", process.stderr, re.MULTILINE
        )
        levels[key] = float(matches[-1]) if matches else None
    return levels


def prepare(folder, source, start, movieSeconds):
    from studio import dump

    music = folder / "music.wav"
    if source:
        studio.ff(
            "-ss",
            start,
            "-t",
            movieSeconds,
            "-i",
            source,
            "-ac",
            2,
            "-ar",
            48000,
            "-c:a",
            "pcm_s16le",
            music,
        )
    result = mix(
        folder / "program.wav",
        music if music.is_file() else None,
        folder / "effects.wav",
        folder / "monitor.wav",
        (folder / "ambience.wav") if (folder / "ambience.wav").is_file() else None,
        cuts=studio.read(folder / "cuts.json")
        if (folder / "cuts.json").exists()
        else (),
    )
    result.update(meter(folder / "monitor.wav"))
    dump(folder / "mix.json", result)
    studio.ff(
        "-i",
        folder / "preview.mp4",
        "-i",
        folder / "monitor.wav",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-b:a",
        "256k",
        folder / "monitor.pending.mp4",
    )
    (folder / "monitor.pending.mp4").rename(folder / "monitor.mp4")
    import level

    level.export(folder)


def approved(folder, bank, cuefile, out):
    """Render only exact approved rows using local, indexed sound IDs."""
    import csv
    import json
    import re

    from studio import dump, pcm

    with wave.open(str(folder / "program.wav"), "rb") as src:
        if src.getframerate() != 48000:
            raise ValueError("Expected 48 kHz")
        n = src.getnframes()
    valid = {r["frame"]: r for r in json.loads((folder / "auditions.json").read_text())}
    selected = {}
    with cuefile.open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            if r["approved"] == "0":
                continue
            if r["approved"] != "1":
                raise ValueError("Approval must be 0 or 1")
            frame = int(r["frame"])
            name = r["file"]
            if (
                frame not in valid
                or frame in selected
                or valid[frame]["file"] != name
                or not re.fullmatch(r"hit-[0-9]+\.wav", name)
            ):
                raise ValueError("Check sound selection")
            at = float(r["seconds"])
            level = float(r["gain_db"])
            if (
                not -48 <= level <= -18
                or not 0 <= at < n / 48000
                or abs(at - valid[frame]["at"]) > 2
            ):
                raise ValueError("Check time and peak level")
            source = (bank / name).resolve()
            if source.parent != bank.resolve():
                raise ValueError("Invalid library")
            signal = pcm(source, 48000, limit=0.65)
            if len(signal) < 100 or studio.db(signal) < -70:
                raise ValueError("Empty sound")
            selected[frame] = (
                round(at * 48000),
                signal * 10 ** ((level - studio.db(signal)) / 20),
            )
    if not selected:
        raise ValueError("승인할 행의 approved 값을 1로 바꾸세요.")
    out.mkdir(mode=0o700)
    prev = 0
    with wave.open(str(out / "approved.wav"), "wb") as dest:
        dest.setparams((1, 2, 48000, 0, "NONE", ""))

        def silence(count):
            while count > 0:
                step = min(count, 48000)
                dest.writeframesraw(bytes(2 * step))
                count -= step

        for start, signal in sorted(selected.values(), key=lambda x: x[0]):
            if start < prev:
                raise ValueError("Approved sounds overlap")
            silence(start - prev)
            sig = signal[: n - start].copy()
            fade = min(960, len(sig))
            sig[-fade:] *= np.linspace(1, 0, fade)
            dest.writeframesraw(np.rint(sig * 32767).astype("<i2").tobytes())
            prev = start + len(sig)
        silence(n - prev)
    if (folder / "music.wav").is_file():
        result = mix(
            folder / "program.wav",
            folder / "music.wav",
            out / "approved.wav",
            out / "monitor.wav",
            (folder / "ambience.wav") if (folder / "ambience.wav").is_file() else None,
            cuts=studio.read(folder / "cuts.json")
            if (folder / "cuts.json").exists()
            else (),
        )
        result.update(meter(out / "monitor.wav"))
        dump(out / "mix.json", result)
    dump(out / "approved.json", list(selected))


if __name__ == "__main__":
    import os
    import sys

    os.umask(0o077)
    approved(*map(Path, sys.argv[1:]))

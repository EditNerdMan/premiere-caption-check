"""Cross-edit reference matching and cautious stem conform, 50 Hz log energy."""

from pathlib import Path
import wave
import numpy as np


def anchors(x, y):
    y = np.asarray(y, dtype=float)
    if len(y) < 500:
        return []

    def means(a):
        c = np.r_[0.0, np.cumsum(a)]
        return (c[250:] - c[:-250]) / 250

    scale = np.sqrt(np.maximum(0.04, means(y * y) - means(y) ** 2))
    out = []
    for t in range(0, len(x) - 249, 250):
        z = np.asarray(x[t : t + 250], dtype=float)
        if z.std() < 0.18:
            continue
        scores = np.correlate(y, z - z.mean()) / (250 * z.std() * scale)
        b = int(scores.argmax())
        other = scores[np.abs(np.arange(len(scores)) - b) > 25].max()
        if scores[b] >= 0.55 and scores[b] - other >= 0.105:
            out.append([t // 50, (b - t) / 50, float(scores[b])])
    return out


def regions(x, y, points):
    # Two independent neighbouring windows must agree before using a stem.
    groups = []
    for t, d, _ in points:
        if (
            not groups
            or t - groups[-1][-1][0] > 15
            or abs(d - groups[-1][0][1]) > 0.041
        ):
            groups.append([])
        groups[-1].append((t, d))
    spans = []
    for g in groups:
        if len(g) < 2:
            continue
        shift = int(round(np.median([d for t, d in g]) * 50))
        for t in range(g[0][0], g[-1][0] + 5):
            i, j = t * 50, t * 50 + shift
            if j < 0 or j + 50 > len(y) or i + 50 > len(x):
                continue
            a, b = x[i : i + 50], y[j : j + 50]
            if min(a.std(), b.std()) < 0.12 or np.corrcoef(a, b)[0, 1] < 0.48:
                continue
            if spans and spans[-1][1] == t and spans[-1][2] == shift / 50:
                spans[-1][1] += 1
            else:
                spans.append([t, t + 1, shift / 50])
    return [s for s in spans if s[1] - s[0] >= 4]


def conform(folder, speech, music, spans):
    from contextlib import ExitStack

    sr = 48000
    with ExitStack() as stack:

        def read(p):
            f = stack.enter_context(wave.open(str(p), "rb"))
            if f.getparams()[:3] != (2, 2, sr):
                raise ValueError("Require 48 kHz stereo PCM16")
            return f

        guide, voice, bg = map(read, (folder / "guide.wav", speech, music))

        def write(name):
            f = stack.enter_context(
                wave.open(stack.enter_context((folder / name).open("xb")), "wb")
            )
            f.setparams(guide.getparams())
            return f

        program, bed = write("program.wav"), write("music.wav")

        def copy(n):
            while n:
                count = min(n, sr)
                program.writeframesraw(guide.readframes(count))
                bed.writeframesraw(bytes(count * 4))
                n -= count

        for start, end, offset in spans:
            first = round((start + offset) * sr)
            size = (end - start) * sr
            if not (
                0 <= guide.tell() <= start * sr < end * sr <= guide.getnframes()
                and 0 <= first
                and first + size <= min(voice.getnframes(), bg.getnframes())
            ):
                raise ValueError("Invalid span")
            copy(start * sr - guide.tell())
            voice.setpos(first)
            bg.setpos(first)
            for j in range(0, size, sr):

                def samples(f):
                    return np.frombuffer(f.readframes(sr), "<i2").reshape(-1, 2)

                k = np.arange(sr) + j
                gain = np.minimum(1, np.minimum(k, size - 1 - k) / 2400)[:, None]
                program.writeframesraw(
                    (samples(guide) * (1 - gain) + samples(voice) * gain)
                    .astype("<i2")
                    .tobytes()
                )
                bed.writeframesraw((samples(bg) * gain).astype("<i2").tobytes())
        copy(guide.getnframes() - guide.tell())


def covered(at, spans):
    return any(a + 0.1 <= at < b - 0.65 for a, b, _ in spans)


def visual_spans(spans, left, right):
    """Require both half-second samples to match away from graphics."""
    out = []
    for a, b, d in spans:
        for t in range(a, b):
            for i in (2 * t, 2 * t + 1):
                j = i + round(d * 2)
                if not (0 <= j < len(right) and i < len(left)):
                    break
                x, y = [
                    p[8:33, 5:75].astype(float).ravel() for p in (left[i], right[j])
                ]
                if min(x.std(), y.std()) < 7 or np.corrcoef(x, y)[0, 1] < 0.72:
                    break
            else:
                if out and out[-1][1] == t and out[-1][2] == d:
                    out[-1][1] += 1
                else:
                    out.append([t, t + 1, d])
    return [s for s in out if s[1] - s[0] >= 4]


def screen(rows, words, samples, fps):
    """Quarantine likely hallucinations. Preserve the full edit list separately."""
    import re
    from collections import Counter

    keep, hidden, rejected = [], [], []
    for row in rows:
        a, b = row["start"] / fps, row["end"] / fps
        local = [w for w in words if a - 0.02 <= (w[0] + w[1]) / 2 < b]
        txt = row["text"]
        tokens = re.findall(r"\w+", txt.lower())
        counts = Counter(tokens)
        nearby = [w[2].strip() for w in words if a - 3 < w[0] < b + 3]
        repetition = (len(tokens) >= 4 and len(counts) <= 2) or (
            len(counts) == 1
            and tokens
            and nearby.count(local[0][2].strip() if local else "") >= 5
        )
        repetition = repetition or (
            len(tokens) >= 6
            and sum(n for _, n in counts.most_common(2)) >= 0.85 * len(tokens)
        )
        repetition = repetition or (len(tokens) == 1 and nearby.count(txt.strip()) >= 4)
        low = local and np.mean([w[3] for w in local]) < 0.16
        if not tokens or repetition or low:
            rejected.append(dict(row, reason="repeat" if repetition else "uncertain"))
            continue
        overlap = any(
            a - 0.6 <= s["t"] <= b + 0.4
            and any(
                y + h > 0.72 and y < 0.95 and x + w > 0.24 and x < 0.76 and w > 0.07
                for x, y, w, h in s["text"]
            )
            for s in samples
        )
        (hidden if overlap else keep).append(row)
    return keep, hidden, rejected


def export_xml(folder):
    """Expose a stereo checked mix and separate editable unlevelled stems."""
    import xml.etree.ElementTree as ET
    from copy import deepcopy

    for source, output in [("Director", "Mix"), ("Native", "Speech")]:
        doc = ET.parse(folder / (source + ".xml"))
        seq = doc.find(".//sequence")
        seq.find("name").text = "Director " + output
        audio = seq.find("media/audio")
        tracks = audio.findall("track")
        if len(tracks) != 3:
            raise ValueError("Unexpected channels")

        def replace(track, name, key, bits):
            clip = track.find("clipitem")
            clip.set("id", "clip-" + key)
            f = clip.find("file")
            f.set("id", "asset-" + key)
            clip.find("name").text = f.find("name").text = name
            f.find("pathurl").text = (
                (folder / name)
                .resolve()
                .as_uri()
                .replace("file:///", "file://localhost/", 1)
            )
            f.find(".//depth").text = str(bits)

        if source == "Director":
            stems = deepcopy(doc)
            stems.find(".//sequence/name").text = "Director Stems"
            for i, track in enumerate(tracks[:2]):
                new = deepcopy(track)
                replace(new, "music.wav", "bg" + str(i), 16)
                stems.find(".//sequence/media/audio").append(new)
            stems.write(folder / "Stems.xml", encoding="utf-8", xml_declaration=True)
        audio.remove(tracks[2])
        for i, track in enumerate(tracks[:2]):
            replace(track, "levelled.wav", "mix" + str(i), 24)
        doc.write(folder / (output + ".xml"), encoding="utf-8", xml_declaration=True)


def process(folder, spans, words, rate, total, reference=()):
    import studio as s
    import broadcast, production, roughcut, spotting
    from types import SimpleNamespace

    fps = float(rate)
    defaults = s.HERE / "defaults"
    p = s.read(defaults / "profile.json")
    p["rhythm"] = s.read(defaults / "timing.json")
    p["bankStyle"] = s.read(defaults / "styles.json")
    s.dump(folder / "words.json", words)
    rows = s.timeline(words, fps, total)
    s.dump(folder / "precision.json", production.refine(rows, words, fps, total))
    s.dump(folder / "corrections.json", broadcast.apply(rows, p.get("policy", {})))
    keep, hidden, rejected = screen(rows, words, s.read(folder / "vision.json"), fps)
    s.dump(folder / "blocked.json", hidden)
    s.dump(folder / "uncertain.json", rejected)
    full = sorted(keep + hidden, key=lambda r: r["start"])
    s.dump(
        folder / "speech-all.json", dict(graphics=full, frames=total, rate=str(rate))
    )
    (folder / "speech-all.srt").write_text(
        "".join(
            f"{i}\n{s.clock(r['start'], fps)} --> {s.clock(r['end'], fps)}\n{r['text']}\n\n"
            for i, r in enumerate(full, 1)
        )
    )
    print(
        "rows",
        len(rows),
        "visible",
        len(keep),
        "burned",
        len(hidden),
        "review",
        len(rejected),
        flush=True,
    )
    if not keep:
        raise ValueError(
            "No free caption areas. Review speech-all.srt against a clean picture."
        )
    opts = SimpleNamespace(
        bank=None,
        fx=defaults / "fx",
        edit=None,
        approved=None,
        page=0,
        design=None,
        exclude=[],
        mute=False,
        roughcut=True,
    )
    original = roughcut.export

    def guarded(out, rows, ideas, words, fps, profile, bank):
        cues = original(out, rows, ideas, words, fps, profile, bank)
        s.dump(out / "before-fx.json", cues)
        allowed = [c for c in cues if covered(c["at"], spans)]
        mapped = []
        for a, b, d in spans:
            for hit in reference:
                at = round(hit["at"] - d, 4)
                if a + 0.1 <= at < b - 0.65:
                    mapped.append(dict(hit, at=at, t=at))
        s.dump(out / "mapped-onsets.json", mapped)
        s.dump(
            out / "baseline.json",
            [spotting.score(allowed, mapped, t) for t in (0.25, 0.5)],
        )
        # Review-only replacement uses timing and spectral category, never the original effect.
        selected = []
        for c in allowed:
            nearby = [
                h
                for h in mapped
                if abs(h["at"] - c["at"]) <= 0.65
                and not any(
                    w[0] < h["at"] + 0.18 and w[1] > h["at"] + 0.02 for w in words
                )
            ]
            if nearby:
                hit = min(nearby, key=lambda h: abs(h["at"] - c["at"]))
                c = dict(c, at=hit["at"], band=hit["band"], source="reference-assisted")
                c.pop("file", None)
            if not selected or c["at"] - selected[-1]["at"] >= 5:
                selected.append(c)
        s.dump(out / "roughcut-fx.json", selected)
        print("safe FX", len(selected), "of", len(cues), flush=True)
        return selected

    try:
        roughcut.export = guarded
        s.finish(folder, keep, p, rate, total, opts)
    finally:
        roughcut.export = original


def thumbnails(video):
    import subprocess, studio as s

    data = subprocess.check_output(
        [
            s.FF,
            "-nostdin",
            "-xerror",
            "-loglevel",
            "error",
            "-i",
            str(video),
            "-an",
            "-vf",
            "fps=2,scale=80:46:flags=area,format=gray",
            "-f",
            "rawvideo",
            "-",
        ]
    )
    return np.frombuffer(data, np.uint8).reshape(-1, 46, 80)


def main():
    """Start with a completed local Director rough cut and a matching reference package."""
    import argparse, os, shutil, studio as s, align, spotting, soundstage, checkout, av

    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("rough", "final", "dialogue", "music", "out"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--effects", type=Path, help="Reference onset times only")
    args = parser.parse_args()
    folder = args.out.resolve()
    src = args.rough.resolve()
    if (src / "guide.wav").exists() or (src / "guide.json").exists():
        parser.error("Use a fresh rough cut with original guide audio in program.wav")
    meta = s.read(src / "ready.json")
    rate = s.Fraction(meta["rate"])
    frames = meta["frames"]
    with av.open(str(src / "picture.mp4")) as f:
        st = f.streams.video[0]
        if (
            st.frames != frames
            or st.average_rate != rate
            or (st.width, st.height) != (1920, 1080)
        ):
            parser.error("Check picture and metadata")
    folder.mkdir()
    for name in ("picture.mp4", "vision.json", "cuts.json", "program.wav"):
        shutil.copyfile(
            src / name, folder / ("guide.wav" if name == "program.wav" else name)
        )
    x, y = map(align.energy, (folder / "guide.wav", args.final))
    audible = regions(x, y, anchors(x, y))
    spans = visual_spans(
        audible, thumbnails(folder / "picture.mp4"), thumbnails(args.final)
    )
    s.dump(folder / "spans.json", spans)
    if not spans:
        raise ValueError("No verified common footage")
    conform(folder, args.dialogue, args.music, spans)
    s.align_tail(folder, frames, rate)
    reference = []
    if args.effects:
        with av.open(str(args.effects)) as f:
            duration = f.duration / 1e6
        reference = spotting.detect(args.effects, duration)
    process(folder, spans, s.read(src / "words.json"), rate, frames, reference)
    soundstage.prepare(folder, None, 0, 0)
    export_xml(folder)
    s.dump(folder / "audit.json", checkout.audit(folder))


if __name__ == "__main__":
    main()

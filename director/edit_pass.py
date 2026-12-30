"""Offline editorial pass. Predict from rough-cut inputs only."""

import re
from bisect import bisect_left
from pathlib import Path
import numpy as np


def propose(words, cuts, energy, duration):
    import rhythm

    # 50 Hz log mean-square trace. A gap in recognition alone is not a cue.
    x = np.asarray(energy, dtype=float)
    if len(x) < 50 or not np.isfinite(x).all() or np.ptp(x) < 0.3:
        return []
    shots = sorted(c for c in cuts if 0 < c < duration)
    words = sorted(words, key=lambda w: w[0])
    starts = [w[0] for w in words]
    ends = np.maximum.accumulate([w[1] for w in words])
    options = []

    def add(t, why, base, band):
        if not 0.25 < t < duration - 0.55:
            return
        i = bisect_left(starts, t + 0.26)
        if i and ends[i - 1] > t - 0.035:
            return
        k = round(t * 50)
        if k < 12 or k + 12 >= len(x):
            return
        local = x[k - 12 : k + 12]
        # Avoid loud transient masking or long silent slates.
        if local.max() < -14 or np.max(x[k : k + 5]) - np.median(local) > 3.4:
            return
        j = bisect_left(shots, t - 0.28)
        cut = j < len(shots) and abs(shots[j] - t) <= 0.28
        word = i and t - ends[i - 1] < 0.55
        score = (
            base
            + 0.8 * cut
            + 0.55 * bool(word)
            + 0.25 * min(2, max(0, np.median(local) - np.mean(x[k : k + 6])))
        )
        if score >= 2:
            options.append(
                dict(
                    at=round(float(t), 3),
                    reason=why,
                    band=band,
                    score=round(float(score), 3),
                )
            )

    for t in shots:
        for d in (0, 0.08, -0.08, 0.16):
            add(t + d, "cut", 1.23 - abs(d), "low")
    for i, (a, b, text, p) in enumerate(words):
        if p < 0.48:
            continue
        kind = rhythm.moment(
            "".join(w[2] for w in words[max(0, i - 2) : i + 1]), "speech"
        )
        if kind != "speech" or text.endswith(("!", "죠", "다.")):
            add(
                b + 0.055,
                kind,
                1.75 if kind != "speech" else 1.1,
                "high" if kind == "question" else "mid",
            )
    chosen = []
    for c in sorted(options, key=lambda c: (-c["score"], c["at"])):
        if all(abs(c["at"] - p["at"]) >= 4.5 for p in chosen):
            chosen.append(c)
    return sorted(chosen, key=lambda c: c["at"])


def write_fx(folder, events, frames):
    import wave, studio as s

    signal = np.zeros(frames, dtype=np.float32)
    for e in events:
        start = round(e["at"] * 48000)
        src = s.effect(e["band"], s.HERE / "defaults/fx")[:10560].copy()
        if not 0 <= start < start + len(src) <= frames:
            raise ValueError("Effect outside sequence")
        src[-720:] *= np.linspace(1, 0, 720)
        src[:96] *= np.linspace(0, 1, 96)
        signal[start : start + len(src)] += src * 10 ** ((-28 - s.db(src)) / 20)
    if s.db(signal) > -18:
        raise ValueError("Check effect overlap")
    with (folder / "spot.wav").open("xb") as handle, wave.open(handle, "wb") as f:
        f.setparams((1, 2, 48000, 0, "NONE", ""))
        f.writeframes((signal * 32767).astype("<i2").tobytes())


def rewrite(rows, fps):
    """Extractive captions only. Unseen claims and ambiguous translations stay on hold."""
    out = []
    for i, r in enumerate(rows):
        t = " ".join(r["text"].split())
        reason = "literal"
        if r.get("check") or re.search("[a-zA-Z]{4,}|[а-яА-Я]", t) or len(t) < 2:
            reason = "review"
        elif re.match(r"^(아,? |어,? |자,? |그럼 |일단은 )", t):
            t = re.sub(r"^(아,? |어,? |자,? |그럼 |일단은 )", "", t)
            reason = "trim"
        m = re.search(r"(\d+(?:\.\d+)?\s*(?:kg|km|킬로그램|미터|분|초|명|개))", t, re.I)
        role = "question" if t.endswith("?") else "speech"
        if (
            i
            and rows[i - 1]["text"].endswith("?")
            and r["start"] - rows[i - 1]["end"] < fps
        ):
            role = "reply"
        if m and reason != "review":
            role = "figure"
        if len(t) > 22 or not t or len(t) * fps > 12 * (r["end"] - r["start"]):
            reason = "review"
        out.append(
            dict(
                source=r["text"],
                text=t,
                start=r["start"],
                end=r["end"],
                role=role,
                decision=reason,
            )
        )
    return out


def artwork(row, profile, design, color, W, H, factor=1):
    from PIL import Image, ImageDraw
    import localfonts

    role = row.get("role", "speech")
    accent = {
        "question": "#FFD566",
        "reply": "#76F2CB",
        "turn": "#FF9769",
        "figure": "#96E9FC",
        "feature": "#FBDC9A",
    }.get(role, "#F9FAF3")
    ink = "#0C1B2A"
    size = int((82 if role in ("figure", "feature") else 68) * factor)
    text = row["text"]
    while size > 26:
        f = localfonts.font_for(None, size, True)
        if f.getlength(text) < W * 0.72:
            break
        size -= 2
    left, top, right, bottom = f.getbbox(text)
    pad = round(size * 0.43)
    width = right - left + pad * 2
    label = row.get("label", "")
    small = localfonts.font_for(None, int(33 * factor), True)
    header = int(49 * factor) if label else 0
    if header:
        width = max(width, int(small.getlength(label)) + pad * 2)
    height = bottom - top + int(1.48 * pad) + header
    card = Image.new("RGBA", (width, height))
    d = ImageDraw.Draw(card)
    if role == "feature":
        d.line((pad, header + 3, width - pad, header + 3), fill=accent, width=3)
    elif role == "figure":
        d.rounded_rectangle((0, header, width - 1, height - 1), radius=10, fill=accent)
    else:
        d.rounded_rectangle(
            (0, header, width - 1, height - 1), radius=9, fill=(9, 21, 36, 222)
        )
        d.rectangle((0, header + 7, 6, height - 8), fill=accent)
    if label:
        w = int(small.getlength(label)) + pad
        d.rounded_rectangle(
            ((width - w) // 2, 0, (width + w) // 2, header + 3), radius=6, fill=accent
        )
        d.text((width / 2, header * 0.48), label, font=small, fill=ink, anchor="mm")
    x = (width - right + left) // 2 - left
    y = header + (height - header - bottom + top) // 2 - top
    stroke = max(2, int(size * 0.06)) if role == "feature" else 0
    if stroke:
        d.text(
            (x + 2, y + 5),
            text,
            font=f,
            fill=ink,
            stroke_fill=ink,
            stroke_width=stroke + 1,
        )
    d.text(
        (x, y),
        text,
        font=f,
        fill=ink if role == "figure" else accent,
        stroke_fill=ink,
        stroke_width=stroke,
    )
    return card


def build(src, out, script, protect=()):
    import shutil, wave
    import studio as s, av, align, soundstage, checkout, supervisor
    from types import SimpleNamespace
    from unittest.mock import patch

    rate = s.Fraction(30000, 1001)
    fps = float(rate)
    rows = []
    if not script or any(
        len(q) != 5
        or q[2] not in ("turn", "figure", "question", "speech", "feature", "reply")
        or len(q[3]) > 45
        or len(q[4]) > 16
        for q in script
    ):
        raise ValueError("Check approved cue format")
    if any(
        not 0 <= a < b
        or len(box) != 4
        or min(box) < 0
        or box[0] + box[2] > 1
        or box[1] + box[3] > 1
        for a, b, box in protect
    ):
        raise ValueError("Check protected areas")
    out.mkdir()
    for name in ("picture.mp4", "program.wav", "vision.json", "cuts.json"):
        shutil.copyfile(src / name, out / name)
    with av.open(str(out / "picture.mp4")) as f:
        st = f.streams.video[0]
        total = st.frames
        if (
            st.average_rate != rate
            or st.start_time
            or (st.cctx.width, st.cctx.height) != (1920, 1080)
        ):
            raise ValueError("Use a 1080p 29.97 zero-start picture")
    s.align_tail(out, total, rate)
    words = s.read(
        src / "words.json" if (src / "words.json").exists() else src / "input.json"
    )
    s.dump(out / "words.json", words)
    draft = rewrite(s.timeline(words, fps, total), fps)
    s.dump(out / "writer-review.json", draft)
    s.dump(out / "storyboard.json", beatsheet(words, fps, total))
    for a, b, role, text, label in script:
        if (
            not 0 <= a < b <= total / fps
            or (rows and rows[-1]["end"] > round(a * fps))
            or not text.strip()
        ):
            raise ValueError("Check editorial timings")
        rows.append(
            dict(
                start=round(a * fps),
                end=round(b * fps),
                text=text,
                role=role,
                label=label,
                kind={"speech": "talk", "question": "question"}.get(role, "focus"),
                check="",
            )
        )
    if not rows:
        raise ValueError("Empty edit")
    p = s.read(s.HERE / "defaults/profile.json")
    p["y"] = 0.826
    p.pop("brief", None)
    events = propose(
        words, s.read(out / "cuts.json"), align.energy(out / "program.wav"), total / fps
    )
    s.dump(out / "suggested-fx.json", events)
    # Without an aligned transcript, don't assume room tone means speech-free.
    if not words:
        events = []
    with wave.open(str(out / "program.wav"), "rb") as f:
        write_fx(out, events, f.getnframes())
    (out / "spot.wav").rename(out / "effects.wav")

    def effects(rows, *args):
        for r in rows:
            r["sound"] = "off"
        return s.db(s.pcm(out / "effects.wav"))

    opts = SimpleNamespace(design=None, page=0, exclude=[], fx=None, mute=False)
    place = s.place

    def protected(row, plate, W, H, p, samples, fps, exclude):
        extra = [
            box
            for start, end, box in protect
            if row["start"] / fps < end and row["end"] / fps > start
        ]
        return place(row, plate, W, H, p, samples, fps, exclude + extra)

    original = s.review

    def review(out, rows, fps):
        s.dump(out / "story.json", rows)
        original(
            out,
            [{k: v for k, v in r.items() if k not in ("role", "label")} for r in rows],
            fps,
        )

    with (
        patch.object(s, "place", protected),
        patch.object(s, "review", review),
        patch.object(s, "paint", artwork),
        patch.object(s, "sounds", effects),
    ):
        s.render(out, rows, p, rate, 1920, 1080, total, opts)
    qc = s.read(out / "qc.json")
    qc["sounds"] = len(events)
    s.dump(out / "qc.json", qc)
    s.dump(out / "timing.json", events)
    supervisor.handoff(out, rows, [{"role": r["role"]} for r in rows], fps)
    s.verify(out, total, rows)
    soundstage.prepare(out, None, 0, 0)
    finalize(out)
    audit = checkout.audit(out)
    s.dump(out / "audit.json", audit)
    print(audit, flush=True)


def finalize(out):
    import studio as s, soundstage, checkout
    import xml.etree.ElementTree as ET

    meta = s.read(out / "level.json")
    audio = out / "levelled.wav"
    if not meta["withinTolerance"]:
        audio = out / "guarded.wav"
        gain = min(10, meta["target"] - meta["before"]["integratedLUFS"])
        s.ff(
            "-n",
            "-i",
            out / "monitor.wav",
            "-af",
            f"volume={gain}dB,aresample=192000,alimiter=limit=0.74:level=0:latency=1,aresample=48000",
            "-c:a",
            "pcm_s24le",
            audio,
        )
        result = soundstage.meter(audio)
        meta = dict(
            meta,
            after=result,
            gain=gain,
            limiter=True,
            withinTolerance=(
                abs(result["integratedLUFS"] - meta["target"]) <= 0.5
                and result["truePeakDBTP"] <= meta["ceiling"]
            ),
        )
        if not meta["withinTolerance"]:
            raise ValueError("Hold for loudness check")
        (out / "level.json").rename(out / "initial-level.json")
        (out / "levelled.wav").rename(out / "initial-levelled.wav")
        audio = audio.rename(out / "levelled.wav")
        s.dump(out / "level.json", meta)
    s.ff(
        "-n",
        "-i",
        out / "preview.mp4",
        "-i",
        audio,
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
        out / "Watch.mp4",
    )
    for name in ("Director", "Native"):
        doc = ET.parse(out / (name + ".xml"))
        a = doc.find(".//sequence/media/audio")
        tracks = a.findall("track")
        if len(tracks) != 3:
            raise ValueError("Channel layout")
        a.remove(tracks[2])
        for track in tracks[:2]:
            track.find("clipitem/name").text = audio.name
            f = track.find("clipitem/file")
            f.find("name").text = audio.name
            f.find(".//depth").text = "24"
            f.find("pathurl").text = (
                audio.resolve().as_uri().replace("file:///", "file://localhost/", 1)
            )
        doc.find(".//sequence/name").text = "Studio " + out.name + " " + name
        doc.write(out / (name + "Mix.xml"), encoding="utf-8", xml_declaration=True)
    s.dump(out / "audit.json", checkout.audit(out))


def beatsheet(words, fps, total):
    """Recover phrases split across ASR line boundaries. Never overwrite a transcript."""
    import studio as s

    if not words:
        return []
    phrases = [
        (
            r"([가-힣]{1,8}만큼은) 자신 있(?:다|어요|습니다)(?= |[.!?]|$)",
            r"\1 자신 있다!",
            "turn",
        ),
        (
            r"([가-힣]{1,6})(?:이|가|은|는) 어떻게 되(?:시나요|세요|시죠)\?",
            "particle",
            "question",
        ),
        (
            r"(\d+(?:\.\d+)?\s*(?:kg|km|킬로그램|미터|시간|분|초|개|명)) 정도 (?:나가고 있습니다|나갑니다|걸립니다|돼요|됩니다)",
            r"약 \1",
            "figure",
        ),
        (
            r"([가-힣]{2,8}(?:이|가)) (좋은|빠른|느린|강한) (스타일|편)(?:이에요|입니다)",
            r"\1 \2 \3",
            "reply",
        ),
        (
            r"([가-힣]{1,8}?)(?:이랑|랑|하고) (지치지 않는|흔들리지 않는|포기하지 않는) ([가-힣]{1,8})[.!]",
            r"\1 + \2 \3",
            "figure",
        ),
        (
            r"(?:다 |모두 )(모으|채우|끝내|해내)니까 (?:기분|마음)이? (?:너무 |정말 )?좋(?:습니다|아요)",
            r"다 \1니 기분 최고!",
            "feature",
        ),
        (r"어떤 ([가-힣]{2,6})인지 (?:한번 |좀 )?설명", r"어떤 \1일까요?", "question"),
    ]

    def particle(m):
        noun = m[1]
        return noun + ("은요?" if (ord(noun[-1]) - 44032) % 28 else "는요?")

    text = ""
    owners = []
    for i, (a, b, w, p) in enumerate(words):
        piece = w.strip()
        if not piece:
            continue
        if text:
            text += "\n" if a - words[i - 1][1] > 0.65 else " "
            owners.append(i)
        text += piece
        owners.extend([i] * len(piece))
    selected = []
    for pattern, template, role in phrases:
        for m in re.finditer(r"(?<!\S)" + pattern, text):
            i, j = owners[m.start()], owners[m.end() - 1]
            evidence = words[i : j + 1]
            if (
                np.mean([w[3] for w in evidence]) < 0.72
                or words[j][1] - words[i][0] > 4.5
            ):
                continue
            if re.match(
                r"\s*(?:고 하기|고 말|라고|않|아니|없|못|안 |말고|아닌|없어)",
                text[m.end() :],
            ):
                continue
            if role == "figure" and re.search(
                r"(?:아니|설마|안 |못 |최소|최대|미만|이상|이하|넘는|고작)\s*$",
                text[max(0, m.start() - 9) : m.start()],
            ):
                continue
            caption = particle(m) if template == "particle" else m.expand(template)
            start = words[i][0]
            end = min(
                total / fps,
                max(words[j][1] + 0.12, start + max(1.25, len(caption) / 10)),
            )
            if end - start < 1 or end - start > 5:
                continue
            selected.append(
                dict(
                    cue=[round(start, 3), round(end, 3), role, caption, ""],
                    evidence=[" ".join(w[2].strip() for w in evidence)],
                    reviewOnly=True,
                )
            )
    for c in outline(s.timeline(words, fps, total), fps):
        if any(
            w[0] < c["cue"][1] and w[1] > c["cue"][0] and w[3] < 0.42 for w in words
        ):
            continue
        selected.append(c)
    result = []
    for c in selected:
        a, b = c["cue"][:2]
        if any(a < q["cue"][1] + 0.35 and b > q["cue"][0] - 0.35 for q in result):
            continue
        result.append(c)
    return sorted(result, key=lambda c: c["cue"][0])


def outline(rows, fps):
    """Pair setup and response, preserve negatives and amounts, retain original evidence."""
    draft = rewrite(rows, fps)
    sheet = []
    recent = {}
    last = -10
    for i, r in enumerate(draft):
        start = r["start"] / fps
        end = r["end"] / fps
        if r["decision"] == "review" or start < last + 0.25 or end - start < 0.85:
            continue
        text = r["text"]
        previous = draft[i - 1] if i else None
        nearby = (
            previous
            and previous["decision"] != "review"
            and 0 <= start - previous["end"] / fps < 1.3
        )
        question = nearby and previous["text"].endswith("?")
        role = r["role"]
        label = ""
        origin = [i]
        if question:
            origin.insert(0, i - 1)
            role = "reply" if role != "figure" else role
        if re.search(r"^(하지만|그런데|근데|반대로|오히려|막상)\s", text):
            role = "turn"
        if (
            re.search("(?:아닌|없|못|않|아니|대략|정도|거의|쯤|예상)", text)
            and role == "figure"
        ):
            # Amounts are not standalone facts when qualified.
            role = "speech"
        if role == "speech" and not question:
            if not re.search("드디어|마침내|결국|처음으로|마지막|완성|성공", text):
                continue
            role = "feature"
        # Repetition after a pause can be an intentional callback.
        key = re.sub(r"\W", "", text)
        if not key or start - recent.get(key, -20) < 3:
            continue
        recent[key] = start
        if len(text) > 18 and role != "question":
            continue
        sheet.append(
            dict(
                cue=[round(start, 4), round(end, 4), role, text, label],
                evidence=[draft[j]["source"] for j in origin],
                reviewOnly=True,
            )
        )
        last = end
    return sheet


def main():
    import argparse, os, studio as s, av

    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument(
        "--approved", type=Path, help="Reviewed JSON with script and optional protect"
    )
    args = parser.parse_args()
    src = args.folder.resolve()
    out = args.destination.resolve()
    if args.approved:
        edit = s.read(args.approved)
        build(src, out, edit["script"], edit.get("protect", []))
        return
    with av.open(str(src / "picture.mp4")) as movie:
        stream = movie.streams.video[0]
        fps = float(stream.average_rate)
        total = stream.frames
    candidates = beatsheet(s.read(src / "words.json"), fps, total)
    with out.open("x", encoding="utf-8") as f:
        import json

        json.dump(
            dict(script=[c["cue"] for c in candidates], notes=candidates, protect=[]),
            f,
            ensure_ascii=False,
            indent=2,
        )


if __name__ == "__main__":
    main()

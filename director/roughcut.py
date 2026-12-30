"""Contextual review and bounded learned timing for rough cuts."""

import math
import re


def suggest(rows, ideas, fps):
    last = -100
    result = []
    for i, (r, item) in enumerate(zip(rows, ideas, strict=True)):
        if r["start"] / fps - last < 6 or r.get("check"):
            continue
        role = item["role"]
        if role not in {"question", "reply", "reaction", "focus"}:
            continue
        text = " ".join(r["text"].split())
        if len(text) < 3:
            continue
        if role == "reply" and i and "?" in rows[i - 1]["text"]:
            context = rows[i - 1]["text"]
            title = "답변  “" + text + "”"
        elif role == "question" or text.endswith("?"):
            title = text
            context = ""
        elif re.search(r"\d+(?:\.\d+)?\s*(?:명|년|원|개|회|시간|분|배|%)", text):
            title = "숫자로 보는 현장  " + text
            context = ""
        else:
            title = "“" + text + "”"
            context = ""
        if len(title) > 32:
            continue
        last = r["start"] / fps
        result.append(
            {
                "start": r["start"],
                "end": r["end"],
                "text": title,
                "context": context,
                "role": role,
                "reviewOnly": True,
            }
        )
    return result


def auditions(rows, ideas, words, fps, profile, bank):
    import rhythm
    import soundstage
    import spotting

    basic = soundstage.candidates(rows, ideas, fps, bank)
    model = profile.get("rhythm")
    learned = (
        rhythm.select(rows, ideas, fps, model, max(1, len(basic)), bank)
        if model and rows
        else []
    )
    pool = spotting.snap(basic, words)
    for cue in learned:
        if cue["support"] >= 20 and cue["score"] >= 0.04:
            pool.append({**cue, "source": "learned"})
    chosen = []
    for c in sorted(pool, key=lambda a: (a["source"] != "learned", a["at"])):
        at = c["at"]
        if not math.isfinite(at) or not 0 <= at < rows[-1]["end"] / fps - 0.55:
            continue
        if any(w[0] < at + 0.18 and w[1] > at + 0.02 for w in words):
            continue
        if any(abs(at - e["at"]) < 6 or c["frame"] == e["frame"] for e in chosen):
            continue
        chosen.append(c)
    return sorted(chosen, key=lambda a: a["at"])


def export(out, rows, ideas, words, fps, profile, bank):
    import studio

    titles = suggest(rows, ideas, fps)
    studio.dump(out / "writer-cues.json", titles)
    (out / "writer-cues.srt").write_text(
        "".join(
            f"{i}\n{studio.clock(t['start'], fps)} --> {studio.clock(t['end'], fps)}\n{t['text']}\n\n"
            for i, t in enumerate(titles, 1)
        )
    )
    cues = auditions(rows, ideas, words, fps, profile, bank)
    import supervisor

    supervisor.color_effects(cues, ideas, bank)
    studio.dump(out / "roughcut-fx.json", cues)
    return cues


def split_long(rows, words, fps):
    """Split at an observed word boundary, preserving the entire edited text."""
    import studio

    output = []
    for row in rows:
        a, b = row["start"], row["end"]
        text = row["text"]
        cuts = [i for i, c in enumerate(text) if c == " " and 7 <= i <= len(text) - 8]
        if len(text) < 23 or not cuts or b - a < fps * 2.6:
            output.append(row)
            continue
        i = min(cuts, key=lambda n: abs(n - len(text) / 2))
        ideal = a + (b - a) * i / len(text)
        candidates = [
            round(t * fps)
            for t, _, token, prob in words
            if prob >= 0.5
            and token.strip()
            and text[i + 1 :].startswith(token.strip())
            and a + fps <= t * fps <= b - fps
            and abs(t * fps - ideal) <= 0.55 * fps
        ]
        if not candidates:
            output.append(row)
            continue
        mid = min(candidates, key=lambda v: abs(v - ideal))
        for start, end, part in [(a, mid, text[:i]), (mid, b, text[i + 1 :])]:
            output.append(
                {
                    **row,
                    "start": start,
                    "end": end,
                    "text": part,
                    "kind": studio.classify(part),
                }
            )
    return output

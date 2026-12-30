"""Prefer a specific, reliably spoken brief over inferred mental states."""

import itertools
import math
import re


def spoken_brief(words, start, end, cuts):
    for i, (t, _, token, _) in enumerate(words):
        if not start - 3 <= t <= end or not re.fullmatch(
            r"(팀명|이름|제목|분위기|느낌|음악|노래)(도|은|는|을|를)?", token.strip()
        ):
            continue
        for size in (3, 2):
            span = words[i : i + size]
            if len(span) != size or any(
                not w[3] >= 0.88 or not w[1] > w[0] for w in span
            ):
                continue
            if any(not 0 <= b[0] - a[1] <= 0.35 for a, b in itertools.pairwise(span)):
                continue
            pieces = [w[2].strip() for w in span]
            if size == 3 and not re.fullmatch("[가-힣]{1,6}고", pieces[1]):
                continue
            if not re.fullmatch("[가-힣]{1,7}게[.!]?", pieces[-1]):
                continue
            stop = span[-1][1]
            if stop < start - 0.45 or stop > end + 0.5:
                continue
            onset = max(t, max((c for c in cuts if t < c < stop), default=t))
            if onset > span[1][0]:
                continue
            exit_at = min(
                stop + 0.35, next((c for c in sorted(cuts) if c >= stop), stop + 0.35)
            )
            if not 1.5 <= exit_at - onset <= 4:
                continue
            return {
                "start": onset,
                "end": exit_at,
                "lead": pieces[0] + " ",
                "emphasis": " ".join(pieces[1:]),
                "source": "speech",
                "reviewOnly": True,
            }
    return None


def choose(rows, words, cuts, profiles, rate, folder):
    import json
    from pathlib import Path

    from graphic_copy import prepare

    if not math.isfinite(rate) or rate <= 0:
        raise ValueError("invalid rate")
    entries = []
    selected = []
    held = []
    for row in sorted(rows, key=lambda r: r["start"]):
        text = row["text"]
        if text not in profiles:
            held.append(dict(row, reason="no approved profile"))
            continue
        spec = profiles[text]
        start, end = row["start"], row["end"]
        choice = None
        if spec.get("prefer_brief"):
            choice = spoken_brief(words, start / rate, end / rate, cuts)
        if choice:
            start, end = round(choice["start"] * rate), round(choice["end"] * rate)
            template = spec["brief"]
            edits = {
                template["lead"]: choice["lead"],
                template["emphasis"]: choice["emphasis"],
            }
            if len(edits) != 2:
                raise ValueError("distinct style runs required")
            text = choice["lead"] + choice["emphasis"]
        else:
            template = spec
            edits = {spec["run"]: text}
        if start < 0 or end <= start or selected and start < selected[-1]["end"]:
            held.append(dict(row, reason="timing conflict"))
            continue
        selected.append(
            {
                "start": start,
                "end": end,
                "text": text,
                "source": "speech" if choice else "reaction",
                "reviewOnly": True,
            }
        )
        entries.append({"path": template["path"], "edits": edits})
    for cue, asset in zip(selected, prepare(entries, folder), strict=True):
        cue["graphic"] = asset
    result = {"placements": selected, "held": held}
    (Path(folder) / "cues.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2)
    )
    return result


def compare_passes(primary, alternate):
    """Flag alternate readings of the same shot without selecting by reference."""
    conflicts = []
    for row in primary:
        choices = []
        for alt in alternate:
            overlap = min(row["end"], alt["end"]) - max(row["start"], alt["start"])
            longest = max(row["end"] - row["start"], alt["end"] - alt["start"])
            if longest > 0 and overlap * 2 >= longest:
                choices.append(alt["text"])
        if set(choices) != {row["text"]}:
            conflicts.append(dict(row, alternatives=sorted(set(choices)), reviewOnly=True))
    return conflicts

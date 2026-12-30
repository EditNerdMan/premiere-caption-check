"""Review proposed comic beats against local speech. Preserve human notes."""

import re
from difflib import SequenceMatcher

SERIOUS = re.compile(
    r"장례|추모|부상|사망|피해자|사고 현장|상실|진단|응급|수술실|수술을|환자분|중환자|암 치료|항암|위험해|폭력|눈물이 나"
)
COACH = re.compile(r"조언|피드백|교수님|수정해|고쳐야|문제점|반복되|복붙|해야 되|틀렸")
AUTO = {"context-rank", "writer-ranked", "questions", "reversal", "callback", "contrast"}


def evaluate(notes, words):
    keep = []
    held = []
    quiet = []
    recent = {}
    last = None
    for n in sorted(notes, key=lambda x: x["cue"][0]):
        t, end, _, _text = n["cue"][:4]
        context = " ".join(
            w[2].strip() for w in words if t - 9 <= w[0] < end and w[3] >= 0.55
        )
        reasons = []
        if SERIOUS.search(context):
            reasons.append("sensitive context")
        if COACH.search(context) and (
            context.count("?") >= 2 or context.count("복붙") >= 2 or "피드백" in context
        ):
            reasons.append("instruction or critique")
        if not n.get("reviewOnly") or n.get("signal") not in AUTO:
            if reasons:
                quiet.append({"start": t, "end": end, "reasons": list(reasons)})
            keep.append(n)
            continue
        phrase = re.sub(r"[^가-힣0-9a-z]", "", _text.lower())
        recent = {k: stop for k, stop in recent.items() if t - stop < 45}
        if phrase and phrase in recent:
            reasons.append("repeated punchline")
        elif len(phrase) >= 6 and any(
            len(x) >= 6 and SequenceMatcher(None, x, phrase).ratio() >= 0.88
            for x in recent
        ):
            reasons.append("near repeat")
        if n.get("signal") in ("reversal", "callback") and n.get("reveal") is not None:
            if t < n["reveal"]:
                reasons.append("before reveal")
        if last is not None and t - last < 5:
            reasons.append("reaction spacing")
        if reasons:
            quiet.append({"start": t, "end": end, "reasons": list(reasons)})
            held.append({"note": n, "reasons": reasons})
        else:
            keep.append(n)
            recent[phrase] = end
            last = end
    return keep, held, quiet


def intent(row):
    line = row["line"]
    if row.get("callback") or re.search("반대로|생각보다|지면 안|반전", line):
        return "기대와 현실"
    if re.search("동명|이름이 같|복붙|말장난", line):
        return "말장난"
    if re.search("욕심|의심|못 믿|진짜 맞", line):
        return "욕심·의심"
    if re.search("다음은|넘어가|마무리", line):
        return "진행 전환"
    if re.search("잠깐|잠시만", line):
        return "잠시 멈춤"
    return "상황 해설"


def audition(rows, words, quiet, duration, spacing=5.0):
    """Check shifted effect times independently of the caption anchor."""
    last = None
    for row in sorted(rows, key=lambda r: r["at"]):
        at = row["at"]
        reasons = row["hold"]
        if not 0 <= at < duration:
            reasons.append("outside program")
        if any(a - 0.12 <= at <= b + 0.18 and text.strip()
               for a, b, text, _ in words):
            reasons.append("voice at effect")
        if any(q["start"] - 0.4 <= at <= q["end"] + 0.4 for q in quiet):
            reasons.append("protected beat")
        if last is not None and at - last < spacing:
            reasons.append("effect spacing")
        if reasons:
            row["listen"] = False
            row["play"] = False
        elif row["listen"]:
            last = at

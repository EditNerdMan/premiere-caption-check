"""Review proposed comic beats against local speech. Preserve human notes."""

import re

SERIOUS = re.compile(
    r"장례|추모|부상|사망|피해자|사고 현장|상실|진단|응급|위험해|폭력|눈물이 나"
)
COACH = re.compile(r"조언|피드백|교수님|수정해|고쳐야|문제점|반복되|복붙|해야 되|틀렸")
AUTO = {"writer-ranked", "questions", "reversal", "callback", "contrast"}


def evaluate(notes, words):
    keep = []
    held = []
    quiet = []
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
        if reasons:
            quiet.append({"start": t, "end": end, "reasons": list(reasons)})
        if not n.get("reviewOnly") or n.get("signal") not in AUTO:
            keep.append(n)
            continue
        if last is not None and t - last < 5:
            reasons.append("reaction spacing")
        if reasons:
            held.append({"note": n, "reasons": reasons})
        else:
            keep.append(n)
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

"""Offline rundown, evidence register and independent delivery holds."""

import hashlib
import json
import re
from pathlib import Path

import writer


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def assess(row, ref=None):
    text = row["text"].strip()
    issues = []
    if row.get("check") or "�" in text or not text:
        issues.append("원음")
    if re.search(
        r"\d|최초|유일|최대|최소|전국|세계|최고|퍼센트|[일이삼사오육칠팔구십백천만억]+(?:명|원|년|월|회|위|배)",
        text,
    ):
        issues.append("수치·단정")
    if ref is not None:
        if ref["digest"] != digest(text):
            issues.append("대사 변경")
        elif not ref.get("source", "").strip() or not ref.get("excerpt", "").strip():
            issues.append("출처 누락")
        elif text != ref["excerpt"].strip():
            issues.append("자료 불일치")
        else:
            issues = [k for k in issues if k != "수치·단정"]
            return issues, "자료 문구 일치"
    return issues, "미대조"


def rundown(rows, scenes, labels, fps, refs=()):
    index = {r["start"]: r for r in rows}
    evidence = {int(r["frame"]): r for r in refs}
    if (
        len(index) != len(rows)
        or len(evidence) != len(refs)
        or evidence.keys() - index.keys()
    ):
        raise ValueError("Duplicate or unknown source frame")
    log = []
    options = {}
    for r, l in zip(rows, labels, strict=True):
        t = r["start"]
        if l["frame"] != t:
            raise ValueError("Speaker alignment")
        flags, status = assess(r, evidence.get(t))
        who = l["speaker"] if l["confirmed"] else "화자 미확정"
        options[t] = (flags, who)
        log.append(
            {
                "frame": t,
                "digest": digest(r["text"].strip()),
                "text": r["text"],
                "speaker": who,
                "review": flags,
                "status": status,
                "source": evidence.get(t, {}).get("source", ""),
            }
        )
    lines = [
        "구성 대본 초안 | 대사·자료 문자 대조 전용. 사실 여부와 화자는 편집자가 확인합니다."
    ]
    drafts = []
    for i, scene in enumerate(scenes):
        usable = []
        for q in scene["quotes"]:
            t = q["frame"]
            if index[t]["text"] != q["text"]:
                raise ValueError("Stale quote")
            if not options[t][0] and re.search("[가-힣]", q["text"]):
                usable.append(q)
        tag = "오프닝" if not i else "엔딩" if i == len(scenes) - 1 else "전개"
        lines += [
            "",
            f"{i + 1:02} {tag}  {writer.clock(scene['frame'], fps)} – {writer.clock(scene['end'], fps)}",
        ]
        if not usable:
            lines.append("보류 · 원음과 자료를 대조한 뒤 구성")
            continue
        key = max(usable, key=lambda x: ("?" in x["text"], min(26, len(x["text"]))))
        t = key["frame"]
        lines.append(f"현장음  {writer.clock(t, fps)}  {options[t][1]}  {key['text']}")
        answer = next((q for q in usable if q["frame"] > t), None)
        if "?" in key["text"] and answer:
            lines.append(
                f"후속 발화  {writer.clock(answer['frame'], fps)}  {answer['text']}"
            )
        v = key["text"].strip().rstrip(".!~")
        if "?" in v:
            na = f"“{v}” 질문 뒤에 잠시 머물러 봅니다."
        elif tag == "엔딩":
            na = f"“{v}” 이 말을 끝으로 인사를 나눕니다."
        elif tag == "오프닝":
            na = f"“{v}” 오늘은 이 한마디로 시작합니다."
        else:
            na = f"“{v}” 이 대목을 잠시 짚어봅니다."
        if len(na) <= scene["budget"]:
            drafts.append({"source": t, "start": scene["end"], "text": na})
            lines.append(f"해설 후보  {writer.clock(scene['end'], fps)}  {na}")
        else:
            lines.append("해설 생략 · 현장음 유지")
    return log, drafts, "\n".join(lines) + "\n"


def export(folder, refs=(), name="desk"):
    import studio as s

    folder = Path(folder)

    ready = s.read(folder / "ready.json")
    holds = set(ready["flags"])
    rows = [dict(r, check=r["start"] in holds) for r in ready["graphics"]]
    fps = float(s.Fraction(ready["rate"]))
    log, drafts, text = rundown(
        rows,
        s.read(folder / "brief.json"),
        s.read(folder / "direction.json"),
        fps,
        refs,
    )
    report = {
        "delivery": "HOLD",
        "cues": len(log),
        "review": sum(bool(r["review"]) for r in log),
        "unmatched": sum(r["status"] == "미대조" for r in log),
        "drafts": drafts,
        "evidence": log,
    }
    with (folder / (name + ".json")).open("x") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    with (folder / (name + ".txt")).open("x") as f:
        f.write(text)
    return report


if __name__ == "__main__":
    import os
    import sys

    os.umask(0o077)
    if len(sys.argv) == 3:
        with open(sys.argv[2]) as f:
            export(sys.argv[1], json.load(f), "checked")
    else:
        export(sys.argv[1])

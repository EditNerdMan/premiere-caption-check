"""A callback needs an audible setup, a shared subject and a later payoff."""

import itertools
import re


def recall(words, t, line, risk):
    if re.search("안 틀렸|실패하지 않|포기 안|포기하지 않|못하면|지면 안", line):
        return ""
    if not re.search("실패|못 하|못하|안 되|다시|포기|틀렸|졌어", line):
        return ""
    keys = set(
        re.findall("게임|퀴즈|요리|노래|댄스|춤|미션|도전|운전|달리기|승부", line)
    )
    if not keys:
        return ""
    prior = [w for w in words if t - 90 <= w[0] and w[1] <= t - 3]
    for i in range(len(prior) - 1, -1, -1):
        if not re.search("자신|쉽지|전문|이긴|없어|잘해", prior[i][2]):
            continue
        span = prior[max(0, i - 6) : i + 1]
        if any(y[0] - x[1] > 1.5 for x, y in itertools.pairwise(span)) or any(
            w[3] < 0.75 for w in span
        ):
            continue
        text = " ".join(w[2].strip() for w in span)
        if risk.search(text) or re.search(
            "없지|자신이? 없|안 쉽|못해|아니|않|[?]", text
        ):
            continue
        if any(k in text for k in keys) and re.search(
            "자신 있|자신있|쉽지|전문|이긴|문제없|잘해", text
        ):
            return text
    return ""


def turns(row):
    line = row["line"]
    setup = row.get("setup", "")
    if (
        row.get("signal") in ("smile", "both")
        and re.search("아이디어.{0,3}없|생각이 안", line)
        and re.search("떠오르지 않|모르겠|고민", setup)
    ):
        return ["머쓱", "뜨끔"]
    if (
        re.search("팀명|이름|제목", line)
        and re.search("정해|정할|지어|지을", setup)
        and re.search("생각나는|뭐가 좋|어떤 게", line)
    ):
        return ["고심", "궁리"]
    if re.search(r"후배.{0,9}(지면 안|질 수 없|이겨야)", line):
        return ["선배 체면도 출전 중", "후배 얘기에 승부욕 등판"]
    if re.search(r"선배.{0,9}(지면 안|질 수 없|이겨야)", line):
        return ["선배 앞에서 승부욕 등판", "예의는 잠시 벤치로"]
    if "복붙" in line and ("복붙" in setup or line.count("복붙") >= 2):
        return ["지적도 복사 붙여넣기", "복붙이란 말까지 복붙"]
    if (
        re.search(r"짜증|걱정|제발|안 될", setup)
        and re.search("어머.{0,6}좋|오.{0,4}좋은데", line)
        and not re.search("안 좋|좋지 않", line)
    ):
        return ["걱정이 감탄으로", "걱정은 여기서 조기 퇴근"]
    if re.search("짜증나", setup) and "짜증나" in line:
        return ["같은 마음 한 번 더", "한 번으론 모자란 한숨"]
    if row.get("callback"):
        return ["큰소리의 유통기한은 여기까지", "자신감만 먼저 결승선 통과"]
    if (
        re.search("내가 (형|언니|누나|오빠|선배)", row.get("setup", ""))
        and re.search("동생|후배", line)
        and re.search("배워|가르쳐 줘|가르쳐줘", line)
    ):
        return [
            "오늘은 서열 대신 실력순",
            "선생님이 된 막내" if "막내" in line else "오늘은 내가 배우는 쪽",
        ]
    if (
        re.search("동갑|같은 나이", line)
        and re.search("존댓말|말 놓|말을 놓", line)
        and not re.search("아니|아닌|다른|안 놓", line)
    ):
        return ["나이는 동점 말투는 존대", "동갑 확인 말투 조율 중"]
    if re.search(r"이름.{0,8}(같|똑같)|동명이인", line) and not re.search(
        "않|아니|다른", line
    ):
        return ["한 번 부르면 대답은 둘", "이름 하나 주인 둘"]
    if (
        "사과" in line
        and re.search("미안|잘못", line)
        and re.search("과일|깎아|한 입|먹는", line)
    ):
        return ["사과는 말로 한 입은 덤", "미안함도 한입 크기로"]
    if (
        "배가" in line
        and "배가" in row.get("setup", "")
        and re.search("고파|고프", row["setup"])
        and re.search("출항|떠나|항구", line)
    ):
        return ["고팠던 배가 떠난다", "식탁에서 선착장으로"]
    return []


def payoff(words, row):
    """Avoid waiting for an unrelated next sentence, but never reveal before the trigger."""
    t = row["at"]
    near = [w for w in words if t - 2.7 < w[1] and w[0] < t + 1.2]
    for j, w in enumerate(near):
        if w[2].strip().endswith(("?", ".", "!")):
            prefix = dict(row, line=" ".join(x[2].strip() for x in near[: j + 1]))
            if not row.get("callback") and turns(prefix) == turns(row):
                return max(t, w[1])
    return row["reveal"]

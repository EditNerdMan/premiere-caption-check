"""Extract script candidates locally. Never mark an extraction as approved."""
import re
import unicodedata

SITUATION = re.compile(r"(기본|일반|재미|버럭|강조)?상황(자막)?")
SPEECH = re.compile(r"말자막[가-힣]{0,4}|재미말|강조말|기본말|일반말")
UNSAFE = re.compile(r"[*#@/|→<>+]|\d{3}|://|자막|화면|디자인|좌상단|제작진 요청|하단|첨자|로고|출처|삽입|폰트")


def key(s):
    return re.sub("[^가-힣0-9a-z]", "", unicodedata.normalize("NFC", s).lower())


def pairs(docs, blocked=(), excluded=()):
    seen = {key(t) for t in blocked}
    for episode, lines in docs.items():
        if str(episode) in excluded:
            continue
        speech = ""
        last = -10
        for j, raw in enumerate(lines[:-1]):
            label = re.sub(r"[#()0-9 A-Z]", "", raw.split("*")[0])
            value = lines[j + 1].strip()
            if SPEECH.fullmatch(label):
                speech = re.split(r"[/|]", value)[-1].strip()
                last = j
                continue
            if raw.startswith(("#", "(")) and not SITUATION.fullmatch(label):
                speech = ""
            if not SITUATION.fullmatch(label) or not 2 <= j - last <= 5:
                continue
            token = key(value)
            if (not 4 <= len(key(speech)) <= 65 or not 3 <= len(token) <= 25
                    or UNSAFE.search(value + " " + speech) or token in seen
                    or token in key(speech) or value.startswith(("-", "[", "("))
                    or not re.search("[가-힣]", value)):
                continue
            seen.add(token)
            yield dict(episode="script-" + str(episode), position=j, label=label,
                       line=speech, target=value, role="situation", approved=False,
                       provenance="script adjacency, screen unverified")

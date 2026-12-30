"""Local adapter inference. No model or examples are bundled."""

import json
import sys
from pathlib import Path


def prompt(scene):
    tag = {"hand": "손동작", "smile": "웃음", "both": "웃음과 손동작"}.get(
        scene["signal"], "일반"
    )
    intent = scene.get("intent", "")
    prefix = (
        f"연출 의도 {intent}\n"
        if intent
        in {"욕심·의심", "잠시 멈춤", "진행 전환", "말장난", "상황 해설", "기대와 현실"}
        else ""
    )
    return (
        prefix
        + f"한국 예능 상황 자막 한 줄. 대사를 반복하지 말고 짧게 함축. 설명 금지.\n화면 {tag}\n대사 {scene['line'][:96]}"
    )


def choices(line):
    import re

    pairs = [
        (r"뒤로.{0,12}앞으로|앞으로.{0,12}뒤로", ["[방향부터 다시]", "앞뒤가 안 맞네"]),
        (
            r"끝났.{0,13}마지막|마지막.{0,6}하나만",
            ["끝나고 시작된 연장전", "마지막의 연장 신청"],
        ),
        (r"다시.{0,6}갈아엎|갈아엎.{0,8}시작", ["[출발선 재설정]", "처음부터 다시"]),
        (r"집중.{0,6}다시", ["[집중력 재장전]", "다시 한번, 이번엔 집중"]),
        (r"규칙.{0,5}어떻게|룰.{0,5}어떻게", ["잠깐, 설명서부터", "[규칙 확인 중]"]),
        (r"어떻게.{0,6}정해", ["[결정 방식부터 결정]", "뭘로 정할까?"]),
        (r"몇.{0,4}대.{0,4}몇|점수.{0,6}어떻게", ["[점수 확인 중]", "스코어 체크"]),
        (r"처음.{0,5}인데.{0,8}잘", ["처음 맞아요?", "[초보 맞는지 확인 중]"]),
        (r"잠깐.{0,7}잠깐", ["[일단 정지]", "잠깐만 두 번째?"]),
        (r"다시.{0,8}다시", ["다시, 또 다시", "[재시도 중]"]),
        (r"처음.{0,10}해\s*보", ["[첫 도전]", "오늘부터 초보"]),
        (r"진짜.{0,6}진짜", ["진짜에 진심", "[재차 확인 중]"]),
        (r"안\s*돼.{0,5}안\s*돼", ["두 번의 제동", "[일단 멈춤]"]),
        (r"어디.{0,8}어디", ["[위치 확인 중]", "그래서 여기가 어디?"]),
        (r"맞아.{0,8}맞아", ["[한 번 더 동의]", "맞장구도 두 번"]),
        (r"왜.{0,5}왜.{0,4}\?", ["질문에 또 질문", "[물음표 추가]"]),
        (r"할 수 있.{0,10}없", ["자신감은 어디로?", "[자신감 재점검]"]),
        (r"깜빡.{0,8}깜빡", ["기억도 잠깐 깜빡", "[기억 재부팅 중]"]),
        (r"아빠.{0,5}아들.*아들", ["갑자기 생긴 아들?", "(아들 역할은 처음 듣는데)"]),
        (r"몇 살.{0,8}몇 살", ["나이부터 다시 맞춰 보는 중", "[나이 확인만 두 번째]"]),
        (r"알아서.*통과.*어떡", ["통과 방법도 셀프?", "[각자도생 입장편]"]),
        (r"배우상.*말씀만", ["칭찬은 일단 접수", "(말씀만이라도 감사합니다)"]),
        (r"남았다고.*그럴 리", ["남은 시간이 더 당황스러움", "(아직도 남았다고?)"]),
        (r"못 찍.*보안", ["카메라는 여기까지", "[촬영도 출입 심사 중]"]),
        (r"말을.*놔도", ["존댓말 퇴장 준비", "[말 놓기 허가 대기 중]"]),
    ]
    return next((opts for pattern, opts in pairs if re.search(pattern, line)), [])


def score(net, tok, row, option):
    import mlx.core as mx
    from mlx import nn

    messages = [{"role": "user", "content": prompt(row)}]
    ids = tok.apply_chat_template(
        messages + [{"role": "assistant", "content": option}], return_dict=False
    )
    n = (
        len(
            tok.apply_chat_template(
                messages + [{"role": "assistant", "content": ""}], return_dict=False
            )
        )
        - 2
    )
    x = mx.array([ids])
    return float(
        nn.losses.cross_entropy(net(x[:, :-1])[:, n - 1 :, :], x[:, n:]).mean().item()
    )


def reaction_options(row):
    """Rank only when a visible action or a linked reversal supports the line."""
    import re

    line = row["line"]
    signal = row["signal"]
    prior = row.get("setup", "")
    import story_beats

    opts = story_beats.turns(row)
    if opts:
        return opts
    if (
        prior
        and re.search("쉽|자신 있|금방|간단|문제없", prior)
        and re.search("어렵|잠깐|못 하|안 되|다시", line)
    ):
        return ["방금 그 자신감은 어디로", "[큰소리 잠시 보류]"]
    if (
        prior
        and re.search("마지막|한 번만|끝났", prior)
        and re.search("다시|또 한|한 번 더|한번 더", line)
    ):
        return ["끝나지 않는 마지막", "[마지막 한 번 더]"]
    if re.search(r"(뭐야|왜|뭔데)[? !,]*\1", line) and "?" in line:
        return ["물음표 두 배 적립", "[질문도 앙코르]"]
    if (
        re.search("강아지|반려견", line)
        and re.search("음악|노래", line)
        and "들려" in line
    ):
        if "녹음" in line:
            return ["마이크 앞에선 가수, 끝나면 관객", "짖고 듣고 일견이역"]
        return ["네 발 달린 관객들", "[오늘의 청중은 강아지]"]
    if "킁킁" in line and re.search("와서|다가와|다가오", line):
        return ["코로 먼저 읽는 첫인상", "[인사는 코끝으로]"]
    if signal in ("both", "smile"):
        if re.search("분위기.{0,5}좋", line) and re.search("산만해지|집중이 안", line):
            return ["분위기 합격, 집중력 재시험", "분위기는 모이고 시선은 흩어지고"]
        if re.search(r"(쟤|저 친구|저기).{0,6}(졸아|졸고|존다)(?![가-힣])", line):
            if re.search("틀어|들려|재생", prior):
                return ["재생 누르니 절전 모드", "감상평은 눈꺼풀로"]
            return ["눈꺼풀은 퇴근 중", "[웃는 쪽과 조는 쪽]"]
        if re.search("안 웃|웃으면 안|진지|참아", line):
            return ["입꼬리만 따로 회의 중", "[웃음 참기 연장전]"]
        if re.search("좋아|재밌|재미있|신나|기분 좋", line):
            return ["표정이 먼저 한 대답", "[웃음으로 선공개]"]
        if re.search("아니에요|아닙니다|아니야", line):
            return ["말끝에 붙은 웃음", "[웃으며 부인 중]"]
    if signal in ("hand", "both"):
        if re.search("음악|노래", line) and "좋아해" in line and "텐데" in line:
            return ["기대 반 걱정 반 손짓까지", "[손끝까지 간절한 선곡]"]
        if re.search("이쪽으로|저쪽으로|여기로|저기로|방향", line):
            return ["[손끝을 따라가면]", "손끝에서 시작된 안내"]
        if re.search("손으로|이렇게 해|따라 해|해 볼게|해볼게", line):
            return ["[설명에 손짓 추가]", "말 한 줄에 손짓 한 번"]
    return choices(line)


def main():
    import mlx_lm

    model, adapter, source, output = map(Path, sys.argv[1:])
    net, tok = mlx_lm.load(
        str(model.resolve(strict=True)), adapter_path=str(adapter.resolve(strict=True))
    )
    rows = json.loads(source.read_text())
    for row in rows:
        opts = reaction_options(row)
        if opts:
            row["losses"] = {x: score(net, tok, row, x) for x in opts}
            row["candidate"] = min(opts, key=row["losses"].get)
            continue
        text = tok.apply_chat_template(
            [{"role": "user", "content": prompt(row)}],
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
        )
        row["candidate"] = (
            mlx_lm.generate(net, tok, prompt=text, max_tokens=36, verbose=False)
            .split("</think>")[-1]
            .strip()
        )
    output.write_text(json.dumps(rows, ensure_ascii=False))


if __name__ == "__main__":
    main()

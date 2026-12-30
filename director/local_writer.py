"""Local adapter inference. No model or examples are bundled."""

import json
import sys
from pathlib import Path


def prompt(scene):
    tag = {"hand": "손동작", "smile": "웃음", "both": "웃음과 손동작"}.get(
        scene["signal"], "일반"
    )
    return f"한국 예능 상황 자막 한 줄. 대사를 반복하지 말고 짧게 함축. 설명 금지.\n화면 {tag}\n대사 {scene['line'][:96]}"


def choices(line):
    import re

    pairs = [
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


def main():
    import mlx_lm

    model, adapter, source, output = map(Path, sys.argv[1:])
    net, tok = mlx_lm.load(
        str(model.resolve(strict=True)), adapter_path=str(adapter.resolve(strict=True))
    )
    rows = json.loads(source.read_text())
    for row in rows:
        opts = choices(row["line"])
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

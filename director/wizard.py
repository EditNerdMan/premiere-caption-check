"""Interactive local training from paired episodes. Paths are never written to the profile."""

import os
import shlex
import sys
from datetime import datetime
from pathlib import Path

from learn import train


def file(prompt):
    while True:
        text = input(prompt + " > ").strip()
        if not Path(text).is_file():
            text = " ".join(shlex.split(text))
        path = Path(text).expanduser()
        if path.is_file():
            return str(path.resolve())
        print("파일을 다시 확인하세요.")


def run():
    os.umask(0o077)
    print("Director 1.1 · 로컬 연출 학습")
    print(
        "편집이 같은 클린 영상, 종편 영상, 효과음 및 대사 WAV, 프로젝트가 필요합니다."
    )
    print("마지막 한 편은 독립 평가에만 사용합니다. Finder에서 파일을 끌어 넣으세요.")
    total = int(input("검증편 포함 회차 수 [3] > ") or 3)
    if not 2 <= total <= 50:
        raise ValueError("최소 두 편이 필요합니다.")
    episodes = []
    for i in range(total):
        print(f"{i + 1}/{total}", "검증" if i == total - 1 else "학습")
        project = (
            episodes[0]["project"]
            if i and not input("첫 프로젝트 재사용 [Enter] / 변경 [N] > ")
            else file("Premiere .prproj")
        )
        episodes.append(
            {
                "sampling": "cue",
                "project": project,
                "sequence": input("시퀀스 이름 > ").strip(),
                "clean": file("클린 영상"),
                "master": file("종편 영상"),
                "speech": file("대사·현장음 WAV"),
                "effect": file("효과음 WAV"),
            }
        )
    out = (
        Path.home()
        / "Documents"
        / datetime.now().strftime("Director-Learn-%Y%m%d-%H%M%S")
    )
    print("저장 폴더", out, flush=True)
    print(train(episodes, out))
    print("Studio.command에서 profile.json을 레퍼런스로 선택하세요.")


if __name__ == "__main__":
    try:
        run()
    except (ValueError, OSError) as err:
        print(err, file=sys.stderr)
        sys.exit(1)

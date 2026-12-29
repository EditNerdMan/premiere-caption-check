"""Local installation and media preflight. No telemetry or automatic repair."""

import importlib.metadata
import json
import platform
import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def media(target, voice, music, seconds, output, start=0):
    import av

    if music and not voice:
        raise ValueError("배경음 사용 시 대사 분리본이 필요합니다.")
    if output.exists():
        raise FileExistsError("새 출력 폴더를 사용하세요.")

    def duration(path, kind):
        with av.open(str(path)) as src:
            tracks = getattr(src.streams, kind)
            if not tracks:
                raise ValueError("필요한 영상 또는 음성 트랙이 없습니다.")
            stream = tracks[0]
            return (
                float(stream.duration * stream.time_base)
                if stream.duration
                else (src.duration or 0) / 1e6
            )

    length = duration(target, "video")
    span = min(length - start, seconds)
    if span <= 0:
        raise ValueError("처리 구간을 확인하세요.")
    for f in (voice or target, music):
        if f and duration(f, "audio") + 0.06 < start + span:
            raise ValueError("선택한 음원이 영상 구간보다 짧습니다.")
    if shutil.disk_usage(output.parent).free < 500_000_000 + span * 4_000_000:
        raise OSError(
            "저장 공간이 부족합니다. 더 짧은 구간 또는 다른 디스크를 선택하세요."
        )
    return span


def check(root=ROOT):
    status = {}
    status["platform"] = platform.system() == "Darwin" and platform.machine() == "arm64"
    for name in (
        "director",
        "guard-video",
        "review.html",
        "studio.py",
        "Desktop.swift",
    ):
        status[name] = (root / name).is_file()
    for dep in (root / "requirements.txt").read_text().splitlines():
        if "==" not in dep:
            continue
        name, version = dep.split("==")
        try:
            status[name] = importlib.metadata.version(name) == version
        except importlib.metadata.PackageNotFoundError:
            status[name] = False
    try:
        model = Path((root / ".model").read_text().strip())
        status["model"] = all(
            (model / key).is_file() for key in ["weights.safetensors", "config.json"]
        )
    except OSError:
        status["model"] = False
    try:
        with zipfile.ZipFile(root / "Director27.ccx") as z:
            status["panel"] = (
                z.testzip() is None
                and json.loads(z.read("manifest.json"))["host"]["minVersion"]
                == "27.0.0"
            )
    except (OSError, KeyError, ValueError, zipfile.BadZipFile):
        status["panel"] = False
    return status


if __name__ == "__main__":
    status = check()
    print(json.dumps(status, indent=2))
    sys.exit(0 if all(status.values()) else 1)

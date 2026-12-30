#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
test ! -f SHA256SUMS || shasum -a 256 -c SHA256SUMS >/dev/null
codesign --verify --strict "Director Studio 10.app"
.venv/bin/python -B Doctor.py
.venv/bin/python -B -c 'import studio, supervisor, mlx_whisper, soundstage, nativecheck, integrity, recover, writerref, desktop;print("환경 검사 통과 · 미디어 검수는 별도 진행하세요.")'

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
PY=${PY:-.venv/bin/python}
[[ -x "$PY" && -x guard-video && -f .model ]] || { echo "Run Setup.command first";exit 1; }
export MODEL="$(cat .model)"
if [[ -d defaults/model && -x defaults/llm/bin/python ]];then export DIRECTOR_DRAFT_MODEL="$PWD/defaults/model" DIRECTOR_DRAFT_PYTHON="$PWD/defaults/llm/bin/python";fi
echo "EditNerdMan  /  Director Studio"
echo "파일은 Finder에서 터미널로 드래그하세요. 선택 항목은 Enter로 건너뜁니다."
read -r -p "편집할 원본 영상 / Target > " target
read -r -p "대사·현장음 WAV / Optional synced speech stem > " voice
read -r -p "레퍼런스 영상·직접 URL·analysis.json·profile.json / Reference > " ref
read -r -p "디자인 가이드 PDF / Optional PDF > " pdf
read -r -p "효과음 폴더 / Optional WAV folder > " fx
read -r -p "선호 디자인을 반영할 확정 CSV / Optional approved CSV > " approved
read -r -p "수정한 edit.csv / Optional revision > " edit
read -r -p "교정 사전 JSON / Optional terms > " terms
read -r -p "시작 초 / Start [0] > " start
read -r -p "길이 초 / Length [60] > " seconds
clean(){ "$PY" -c 'import sys,shlex,os
s=sys.argv[1].strip()
print(s if os.path.exists(s) or s.startswith("https://") and "\\" not in s else " ".join(shlex.split(s)))' "$1"; }
target=$(clean "$target")
voice=$(clean "$voice")
ref=$(clean "$ref")
args=("$target" "$(dirname "$target")/Director-$(date +%Y%m%d-%H%M%S)" --start "${start:-0}" --seconds "${seconds:-60}")
[[ -z "$voice" ]] || args+=(--voice "$voice")
if [[ -d "$ref" ]]; then args+=(--library "$ref")
elif [[ "$ref" == *profile.json ]]; then args+=(--profile "$ref")
elif [[ -n "$ref" ]];then args+=(--ref "$ref");fi
[[ -z "$pdf" ]] || args+=(--pdf "$(clean "$pdf")")
[[ -z "$approved" ]] || args+=(--approved "$(clean "$approved")")
if [[ -n "$fx" ]];then
  fx=$(clean "$fx")
  if [[ -f "$fx/mid.wav" ]];then args+=(--fx "$fx");else args+=(--bank "$fx");fi
fi
[[ -z "$edit" ]] || args+=(--edit "$(clean "$edit")")
[[ -z "$terms" ]] || args+=(--terms "$(clean "$terms")")
"$PY" studio.py "${args[@]}"
echo "완료 / Open ${args[1]}/index.html"

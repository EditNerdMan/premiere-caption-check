#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export MODEL="$(cat .model)"
if [[ -d defaults/model && -x defaults/llm/bin/python ]];then export DIRECTOR_DRAFT_MODEL="$PWD/defaults/model" DIRECTOR_DRAFT_PYTHON="$PWD/defaults/llm/bin/python";fi
target=${1:-}
if [[ -z "$target" ]];then read -r -p "방송본을 드래그하고 Enter / Drop program > " target;fi
target=$(.venv/bin/python -c 'import sys,os,shlex
s=sys.argv[1].strip()
print(s if os.path.isfile(s) else " ".join(shlex.split(s)))' "$target")
out="$(dirname "$target")/Director-$(date +%Y%m%d-%H%M%S)"
args=("$target" "$out" --seconds 7200)
for name in profile terms approved;do
  ext=json
  if [[ "$name" == approved ]]; then ext=csv;fi
  if [[ -f "defaults/$name.$ext" ]];then args+=("--$name" "defaults/$name.$ext");fi
done
if [[ -d defaults/fx ]];then args+=(--fx defaults/fx);fi
.venv/bin/python studio.py "${args[@]}"
echo "$out/index.html"

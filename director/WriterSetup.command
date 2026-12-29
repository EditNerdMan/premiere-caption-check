#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
test -d .venv || { echo 'Run Install.command first.'; exit 1; }
if [ -e defaults/llm ] || [ -e defaults/model ]; then echo 'Writer files already exist. Keep the existing environment.'; exit 1; fi
mkdir -p defaults
uv venv --python 3.12 defaults/llm
uv pip install --python defaults/llm/bin/python mlx-lm==0.32.2
echo 'Link or copy an authorized local MLX chat model directory to defaults/model. No model is bundled.'

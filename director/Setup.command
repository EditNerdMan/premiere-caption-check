#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
command -v uv >/dev/null || { echo "Install uv first."; exit 1; }
bash build.sh
swiftc -O -suppress-warnings Guard.swift -o guard-video
swiftc -O -suppress-warnings gestures.swift -o gestures
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/python -c 'from huggingface_hub import snapshot_download; print(snapshot_download("mlx-community/whisper-large-v3-turbo",revision="a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb",allow_patterns=["config.json","weights.safetensors"]))' > .model
echo "Ready · Run Studio.command"

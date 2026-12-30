#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
umask 077
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
if [ "$(uname -sm)" != "Darwin arm64" ]; then echo "Apple silicon Mac required"; exit 1; fi
command -v uv >/dev/null || { echo "Install uv and rerun this installer."; exit 1; }
xcrun -f swiftc >/dev/null
if [ -f SHA256SUMS ]; then shasum -a 256 -c SHA256SUMS; fi
if [ -e .venv ] || [ -e "Director Studio 10.app" ]; then
  echo "Use a fresh folder for a new version. The previous installation will be preserved."
  exit 1
fi
bash Setup.command
.venv/bin/python Doctor.py
bash BuildDesktop.command
codesign --verify --strict "Director Studio 10.app"
echo "Director Studio 10 is ready here. Keep this folder together."

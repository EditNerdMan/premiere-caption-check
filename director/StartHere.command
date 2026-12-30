#!/bin/bash
set -euo pipefail
umask 077
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:$PATH"
target="$HOME/Applications/EditNerdMan"
if [ -e "$target" ] || [ -L "$target" ]; then
  echo "기존 설치를 보호했습니다. 설치 폴더에서 Check.command를 실행하세요."
  exit 1
fi
test "$(uname -sm)" = 'Darwin arm64' || { echo "Apple silicon Mac required";exit 1; }
command -v uv >/dev/null || { echo "먼저 uv를 설치하세요. See START.html";exit 1; }
xcrun -f swiftc >/dev/null || { echo "Install Xcode Command Line Tools";exit 1; }
free=$(df -Pk "$HOME" | awk 'END{print $4}')
((free >= 8388608)) || { echo "8 GiB free space required for installation";exit 1; }
test -f SHA256SUMS && shasum -a 256 -c SHA256SUMS >/dev/null || { echo "설치 파일 검증 실패";exit 1; }
mkdir -p "$HOME/Applications"
mkdir "$target"
trap 'echo "설치 중단 · 이전 설치는 변경되지 않았습니다. 새 폴더 확인 / $target"' ERR
while IFS= read -r row; do
  f="${row:66}"
  [[ "$f" != */* && "$f" != .* && -f "$f" && ! -L "$f" ]] || exit 1
  cp -p "./$f" "$target/$f"
done < SHA256SUMS
cp SHA256SUMS "$target/"
cd "$target"
export UV_LINK_MODE=copy
bash Install.command
bash Check.command
echo "설치 완료 · $target/Director Studio 10.app"

#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [[ ! -x director || Analysis.swift -nt director || Link.swift -nt director || main.swift -nt director ]]; then
  echo "Building with Swift · 최초 실행 시 컴파일합니다"
  bash build.sh
fi
kind=$(osascript -e 'button returned of (display dialog "분석할 영상 · EditNerdMan" buttons {"취소", "HTTPS 링크", "영상 파일"} default button 3 cancel button 1)')
if [[ "$kind" = "영상 파일" ]]; then
  src=$(osascript -e 'POSIX path of (choose file with prompt "분석할 영상 선택")')
else
  src=$(osascript -e 'text returned of (display dialog "사용 권한이 있는 공개 영상 파일 주소 (최대 512 MiB) · 인증 링크 제외" default answer "https://")')
  [[ "$src" = https://* ]] || exit 1
fi
range=$(osascript -e 'text returned of (display dialog "시작 초 / 길이 초 / 표본 간격 초 (공백 구분)\n예시 0 7200 1 = 처음부터 최대 두 시간" default answer "0 60 0.5")')
read -r start seconds step rest <<< "$range"
[[ -n "$step" && -z "$rest" ]] || exit 1
dest=$(osascript -e 'POSIX path of (choose folder with prompt "검토 보고서를 저장할 폴더 선택")')
out="${dest}Reference-$(date +%Y%m%d-%H%M%S)"
./director "$src" "$out" "$start" "$seconds" "$step"
open "$out/index.html"

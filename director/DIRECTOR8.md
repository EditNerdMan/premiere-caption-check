# Director Studio 8 · Release candidate

A local Korean broadcast review workflow for Apple silicon and Premiere Pro 27.x. This source candidate is suitable for supervised evaluation. Paid distribution and unattended delivery remain on hold.

[Download the version 8 source](https://github.com/EditNerdMan/premiere-caption-check/archive/refs/heads/director-8-rc.zip) · [Premiere 27 panel](Director27.ccx) · [Previous evaluation guide](DIRECTOR7.md)

## Installation

Extract to a new folder on an Apple silicon Mac with Xcode Command Line Tools and uv. In the director directory run `bash Install.command`. Setup installs Python packages and downloads the Whisper model. Keep the app with its folder. Use a duplicate project with the optional panel. Keep the earlier installation for rollback. This is an ad hoc local build without Developer ID signing or notarization.

## 효과음 검수

1. 동기가 맞는 영상, 대사와 선택한 배경음으로 작업을 만듭니다. 가이드 효과음은 프로젝트와 시작점과 길이가 같은 별도 효과음 WAV입니다. 대사나 음악이 섞인 파일은 사용하지 마세요. 먼저 30초 구간을 사용한다면 가이드도 같은 구간으로 잘라야 합니다.
2. **큐 추출**에서 가이드 WAV를 선택합니다. guide.json과 guide.csv가 생성되며 기존 파일을 덮어쓰지 않습니다. 20ms 단위로 음량이 급격히 오른 지점을 찾아 280ms 안에 중복된 후보를 억제합니다. 효과음의 실제 종류와 사용 의도는 청취해 확인하세요.
3. **Premiere 27**에서 결과 폴더로 새 시퀀스를 조립합니다. 이전·다음 효과음으로 검출 지점에 이동합니다. 가이드가 없으면 대사 기반 추천 위치를 표시합니다. 이동만으로 오디오는 삽입되지 않습니다.
4. **선택 승인**은 guide.csv에서 approved를 0에서 1로 바꾸면 됩니다. seconds는 원래 위치에서 ±0.5초까지, gain_db는 −48에서 −18 사이의 목표 샘플 피크로 조정합니다. 행 순서, id와 sheet 값은 유지하세요. 0은 제외입니다. 가이드 파일, 타임라인, 검토표가 다르거나 승인 구간이 겹치면 렌더를 멈춥니다.
5. **승인분 출력**에서 같은 WAV와 새 결과의 상위 폴더를 선택합니다. guide-approved.wav는 원래 감지 위치부터 최대 1초 또는 다음 감지 지점까지의 모노 발췌입니다. 긴 잔향은 잘릴 수 있습니다. 별도 트랙에 시작점부터 놓고 들어 보세요. 배경음이 있으면 보정 믹스와 측정표도 만듭니다. 기존 믹스와 중복 재생하지 마세요.
6. **기술 검수 보고서**에서 영상 길이와 프레임률, 자막 순서, 오디오 끝 샘플, 음량과 배치 경고를 확인합니다. HOLD는 기술 문제를 먼저 해결하라는 표시입니다. REVIEW 상태에서도 원음·문구·가림·믹스를 사람이 확인해야 합니다. 보고서에는 대사와 로컬 경로를 담지 않습니다.

## What was measured

Two held-out episodes supplied 34m 26.5s of audio. With a 250ms one-to-one matching window, 118 of 133 isolated editorial guide events matched 255 final-track detections (88.7% precision, 46.3% recall). Guide and mix may share source effects. This measures timing recovery from existing editorial work. The dialogue-only baseline matched 6 of 42 and the experimental word-end method matched 4 of 42, so speech-offsets.json remains an optional comparison. No claim of creative equivalence or human productivity is made.

Two 899-frame selections were tested via native Premiere automation. All 26 editable graphics retained their ranges on reopening. The panel navigation time conversion was unit-tested. External customer installation, full programme playback, panel button operation and editor-hours saved remain unverified. No broadcast media, models, personal profiles or effect libraries are supplied. Use assets you have permission to edit. For support, [open an issue](https://github.com/EditNerdMan/premiere-caption-check/issues) with synthetic steps and the minimal technical report only.

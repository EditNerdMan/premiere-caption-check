# Director Studio 6 RC1 · Evaluation build

Apple silicon macOS · optional Premiere Pro 27.x panel · Korean editorial workflow

This source candidate is for supervised evaluation. It is unsigned for distribution. No media, models, profiles, fonts or effect libraries are included. The output is a review cut. Never deliver a generated script or mix without editorial review. Automatic sound placement remains experimental.

## Install and run

Download the [repository ZIP](https://github.com/EditNerdMan/premiere-caption-check/archive/refs/heads/main.zip), extract into a fresh directory and run `bash Install.command` inside director. Install uv and Xcode command line tools first. Setup downloads dependencies and a speech model. Keep Director Studio 6.app next to the installed files. For the optional [Premiere panel](Director27.ccx), open a duplicate project. Version 6 uses a separate plugin ID. Keep earlier installations for rollback.

## 검수 흐름

1. 가편과 처리 길이를 선택합니다. 기본 60초, 최대 7,200초입니다. 대사와 음악이 분리돼 있으면 같은 시작점의 WAV를 지정합니다. 완성 믹스에 음악을 다시 더하지 마세요. 현장음과 대사를 따로 복원하지 않습니다.
2. **5.1 구성안**에서 장면별 현장음, 후속 발화, 여백에 맞춘 해설 후보를 확인합니다. desk.txt는 규칙 기반 초안입니다. AI 원고 버튼은 별도 [로컬 모델 설정](DIRECTOR5.md)이 필요합니다. AI 원고와 자막 전체의 사실성을 보증하지 않습니다.
3. **자료 대조**에는 desk.json의 evidence에서 frame과 digest를 복사한 JSON 배열을 넣습니다. 예시는 `[{"frame":120,"digest":"대사별 해시","source":"회의록 3쪽","excerpt":"자료에 적힌 실제 문장"}]`입니다. checked.json과 checked.txt를 새로 만듭니다. 한 번 생성한 파일은 덮어쓰지 않습니다. 대사 변경, 출처 누락, 문구 차이, 숫자·단정 표현을 확인하세요. 해시는 변경 탐지용입니다. 출처의 진위와 발화자의 주장은 사람이 확인해야 합니다. 외부 검색은 수행하지 않습니다.
4. **5.2–5.4 화자·디자인**에서는 확인된 화자만 시안에 표시합니다. 기존 방송의 디자인별 대표 트랙, 높이, 위치를 집계하고 로컬 팔레트를 조합합니다. concepts에 편집 가능한 SVG 예시를 생성합니다. 긴 문구나 경고 자막은 생략합니다. 원본 그래픽의 레이어 구조나 애니메이션을 복원하지 않습니다.
5. **5.5–5.6 음향**에서는 concepts/ranked.json에서 발화 여백과 학습된 리듬별 사용 빈도를 확인합니다. 표본 12개 미만은 순위 점수 0입니다. 효과음은 직접 듣고 승인하세요. 음악을 따로 입력하면 monitor.mp4와 별도로 levelled.wav를 생성합니다. 기본 검토 목표는 −24 LUFS, 피크 상한은 −2 dBTP입니다. level.json에서 실제 재측정값을 확인하세요. 납품처 기준은 별도 적용합니다.
6. **5.7 Premiere**에서 결과 폴더를 선택해 영상과 투명 자막, 대사와 효과음을 조립합니다. 보정 믹스를 쓰려면 기존 오디오를 음소거하고 levelled.wav를 시작점에 별도로 놓습니다. MOGRT 시험 버튼은 새 시퀀스에 첫 12개까지 넣고 문자나 길이 검증 실패 시 중단합니다. 부분 작업은 남습니다. 마스터 시퀀스에서는 사용하지 마세요.
7. **5.8–5.9 피드백과 검수**에서는 승인된 CSV만 새 프로필 학습에 사용합니다. 검토 시간은 창 활성 상태에서 기록합니다. 새 렌더 후 qc.json, desk.json과 음량 보고서를 함께 확인하세요. HOLD는 사람의 승인 대기 상태입니다. 새 파일, 수정된 대사, 출처 정보는 모두 로컬 비공개 자료로 취급하세요.

## RC1 verification limits

One previously processed programme was rebuilt from cached speech and picture analysis. All 43,110 title frames matched the cue intervals. Premiere 27 retained three full-length clips and a separate 12-graphic proof after reopening. Native host automation and simulated panel tests are separate. A fresh 15-second sample raised one placement warning. None of 82 effect suggestions matched 88 reference detections within 250 ms. Keep automatic effects off. Human editing time, unattended delivery accuracy, customer installation, signing and notarization remain unverified.

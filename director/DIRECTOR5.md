# Director Studio 5 · Apple silicon preview

Turn a rough cut into a time-coded script, an editable caption pass and a sound review sheet. Run locally on macOS. The [Premiere 27 panel](Director27.ccx) is optional.

## 설치와 복구

1. [소스 ZIP](https://github.com/EditNerdMan/premiere-caption-check/archive/refs/heads/main.zip)을 다운로드해 새 폴더에 풉니다. Apple Silicon Mac, Xcode 명령줄 도구와 uv가 필요합니다.
2. director 폴더에서 bash Install.command를 실행합니다. 설치 중 Python 패키지와 Whisper 모델을 내려받습니다. 앱과 옆의 폴더는 함께 두세요. 모델과 방송용 서체, 효과음, 개인 프로필은 배포본에 포함하지 않습니다.
3. 선택 기능인 작가 모델은 bash WriterSetup.command로 런타임을 설치하고 사용 권한이 있는 로컬 MLX 대화 모델 폴더를 defaults/model에 연결합니다. 대화 템플릿이 필요한 기능입니다. 기본 대사록, 구간표, 효과음 큐시트는 이 모델 없이도 생성됩니다.
4. 설치 상태는 .venv/bin/python Doctor.py로 확인합니다. 새 버전은 기존 설치와 분리해 설치하세요. 문제 발생 시 이전 설치를 다시 사용합니다. 이전 결과 폴더를 덮어쓰지 않습니다. 녹화 원본과 검토 자료는 별도 보관하세요.

## 작가와 음향감독 작업

- 가편 영상, 장르, 처리 길이를 정합니다. 길이는 기본 60초이고 최대 7,200초입니다. 새 작업에서 상위 폴더를 선택합니다. 먼저 짧은 구간으로 확인하세요.
- 음악이 이미 들어간 가편만 있을 때는 분리 음원 입력을 비워 둡니다. 대사 WAV를 주면 가편 음원 대신 사용합니다. 같은 시작점과 길이의 대사·배경음을 따로 넣으면 대사 구간에서 배경음을 낮춘 monitor.wav와 monitor.mp4를 만듭니다. 대사·효과음 기반 preview.mp4와 구분하세요. 피크 제한이 적용되지만 방송 납품 음량은 별도로 확인해야 합니다.
- dialogue.csv에는 화자 후보와 대사, brief.json에는 구간별 근거, writer.txt에는 검수 대본과 내레이션 여백이 있습니다. AI 원고를 누르면 선택한 장르에 맞춰 writer-ai.txt에 문구를 제안합니다. 생성 문구는 화면에 자동 삽입하지 않습니다. 원음과 문맥을 대조하세요. 검증되지 않은 감정, 사실, 인명, 숫자는 사용하지 마세요.
- S01 등은 음향 특성에 따른 임시 묶음입니다. 인물 식별 결과가 아닙니다. 화자 시간표는 구간 시작 기준 초 단위 JSON 배열입니다. 예시로 [{"start":0,"end":2.5,"name":"진행자"}]를 사용합니다. 둘 이상 겹치면 이름 대신 겹침을 표시합니다.
- 효과음 폴더에는 색인한 pool.json과 hit-000.wav 등의 로컬 파일이 필요합니다. sound.csv 사본에서 사용할 행만 approved를 1로 바꿉니다. seconds는 원래 타점에서 ±2초, gain_db는 −48부터 −18까지 허용합니다. 승인 큐시트로 효과음 출력을 누르면 별도 폴더에 approved.wav가 생깁니다. 분리 배경음이 있으면 이 승인본을 사용해 monitor.wav도 생성합니다. 기존 효과음 자동 배치는 실험 기능이며 기본으로 꺼져 있습니다.
- 새 렌더 전에는 CSV + SRT로 저장하세요. 현재 패키지와 같은 시간의 승인 CSV로 새 프로필을 만들 수 있습니다. 같은 입력의 상충 없는 교정이 누적되어야 문구가 반영됩니다. 각 프로젝트의 원본과 새 프로필을 구분하세요. 다른 패키지로 이동하기 전에 변경을 저장하세요.
- 시안 학습은 로컬 파일 경로를 나열한 JSON 배열과 python designbank.py inputs.json features.jsonl styles.json으로 실행합니다. 앱에서 학습 스타일을 선택합니다. 별도 디자인 PDF가 우선합니다. 색·배치 통계에 기반한 변형이며 원본 템플릿 복원 기능은 없습니다.

## Host integration and limits

Use Premiere 27.x on a duplicate project. Import the monitor mix only once. Do not combine it with the same dry dialogue. Direct host tests covered media placement, frame checks, save/reopen and one editable MOGRT with a Caption control. The UXP panel install was checked separately. Its full button sequence is experimental. The earlier [26.x binary](Director26.ccx) remains separate.

For a local CER comparison run .venv/bin/python broadcast.py words.json reference.json. The reference is a JSON array of non-overlapping start, end and text entries in seconds. The score ignores punctuation and spaces. A small listening sample is not a transcript for the full programme.

## Privacy and distribution

This is an evaluation build with a local ad hoc signature. A notarized installer, hosted inference, billing, automatic updates and a commercial license are not included. Keep production assets, model weights, templates, audio, learning records and outputs outside the repository. The local writer and speech passes use installed model files. Review the permissions and terms of every input and dependency before deployment. [Contact and pilot](https://editnerdman.github.io/caption-tools/pilot.html).

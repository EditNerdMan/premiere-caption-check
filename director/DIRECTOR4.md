# Director Studio 4 · macOS preview

[Setup](STUDIO.md) · [Train a profile](LEARNING.md) · [Premiere 26 panel](Director26.ccx)

## 시작하기

Apple Silicon Mac에서 이 폴더 전체를 내려받고 Xcode 명령줄 도구와 uv를 준비합니다.
처음 한 번 Setup.command로 의존성과 음성 모델을 설치한 뒤 BuildDesktop.command를 실행합니다.
생성된 Director Studio 4.app은 이 폴더 안에서 실행하세요. 로컬 빌드이며 독립 설치 파일은 제공하지 않습니다.

- 새 작업은 영상과 처리 길이(초)를 지정하고 저장할 상위 폴더를 선택합니다. 대사 WAV를 넣으면 원본 믹스 대신 A1에 사용됩니다. 방송 최종 믹스는 별도 관리하세요.
- 결과 폴더 열기에서 ready.json이 있는 폴더를 선택합니다. 목록에서 자막을 누르면 원본 미리보기가 이동합니다. 저신뢰 구간의 대안 문구는 눌러야 반영됩니다. 인명, 숫자, 외래어, 깨진 문자와 의미를 원음과 대조하세요.
- 문구, 디자인, 효과음 대역을 바꿉니다. CSV + SRT 저장은 새 폴더에 수정표, 자막, 작업시간을 남깁니다. 새 렌더를 선택해야 화면과 음향이 바뀝니다. 이전 폴더와 원본은 유지합니다. 작업을 바꾸거나 앱을 닫기 전에 저장하세요.
- 검수 시간은 기록 시작 후 앱이 활성 상태인 초만 집계합니다. 휴식 중에는 일시정지합니다. 자동 처리 및 사람의 작업 시간을 분리해 비교하세요.
- 새 작업의 실험용 효과음 자동 배치는 기본으로 꺼져 있습니다. 기존 패키지의 새 렌더는 편집표에 지정된 소리를 유지합니다. 별도 대사와 색인된 효과음 폴더를 사용하고 A2를 단독으로 확인하세요. 타점 정확도는 미확보 상태입니다.

## Local workflow

Run ./Setup.command then ./BuildDesktop.command on an Apple silicon Mac with uv and the Swift toolchain. Keep the locally signed app beside its scripts, .model and .venv. This is a source preview, not a notarized standalone installer. Use a private working copy outside any public repository. Do not commit footage, models, project files, edits, prompts or profiles.

| Stage | Function |
|---|---|
| 3.1 | Korean spacing, punctuation, confidence and decode flags. Optional --relisten decodes short windows again for review. |
| 3.2 | Per-design font and colour preferences with preset outline and shadow layers. PDF guidance can override styling. |
| 3.3 | Add a show field to the first training entry for a named profile. Use one programme per manifest. The final episode is reserved for validation. |
| 3.4 | Review-only situation drafts use the preceding line and training phrase lengths. |
| 3.5 | Sparse effect selection records rejection reasons. Always review placement. |
| 3.6 | Premiere 26.x panel can write a new SRT in the selected folder and request import. Select a warning first. Place captions manually. |
| 3.7 | Manual active-window timer and separate export duration in session.json. |
| 3.8 | Native video seeking, flag filtering, alternative text and style editing. |
| 3.9 | Rebuild a revision from the existing picture, audio and analysis. Preserve original cue boundaries. |
| 4.0 | Integrated SwiftUI front end for processing, review and export. |

Optional private defaults go in defaults/profile.json, defaults/terms.json and defaults/fx beside Desktop.swift. Use indexed sound assets you have permission to use. Keep the same bank for revisions. Activate the timer manually. Compare matched sessions with benchmark.py only after checking equivalent deliverables.

## Validation limits

One held-out programme was assembled in Premiere 26 using the direct host bridge. This did not verify the entire UXP button flow. The panel is restricted to 26.x. Native MOGRT text replacement remains experimental. Inspect a copy and keep previous projects. The reference run used isolated dialogue, sampled picture analysis and no OCR. Sound matches failed the timing check, so treat A2 as audition material only. No claim of human time savings, transcription accuracy or delivery readiness is made.

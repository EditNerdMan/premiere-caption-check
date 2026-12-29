# Caption Studio 26 · UXP preview 0.2.0

[Download CCX](https://github.com/EditNerdMan/premiere-caption-check/raw/refs/heads/main/packages/studio26/Caption-Studio-26-0.2.0.ccx) · [SHA-256](../packages/studio26/SHA256SUMS) · [Web tools](https://editnerdman.github.io/caption-tools/check-en.html)

Open the CCX with Creative Cloud Desktop. In Premiere Pro 26.x, open Window → UXP Plugins → EditNerdMan Caption Studio 26 → Caption Studio 26. Previous plugins stay installed. Only user-selected files are requested. There is no network permission.

1. Save a test project with a nonempty active sequence. **Connect** captures the project and sequence IDs, track counts, timeline duration, frame rate and return position. **Demo** has cues at 1.0 and 2.8 seconds. Select Next, then Go. At 25 fps the second cue lands on frame 70. Return restores the captured position.
2. Open a UTF-8 SRT (12 characters/s check), Caption Review team or unresolved TXT, or Caption Translate QC full or requests TXT. Use the current web report format, not private work JSON. Review uses the revised start, falling back to the original on deletion. Translation checks use the group start. All times are elapsed from sequence start. Check sync before marking. A different sequence, duration or track count requires reconnecting. Same-length edits cannot be detected reliably.
3. Mark individual entries Approved, Fix, Hold or Pending. Export a TSV of list position, start milliseconds and current decision before changing lists or closing. TSV is for handoff only. Use **Save review** to keep decisions.
4. **Copy + markers**, then **Confirm**, creates one sequence copy and adds one-frame comment markers for 1–250 pending, fix or hold entries. The source remains active. Look in the project bin for the copy. Existing markers may also be inherited. The copy and marker actions are separate transactions. If verification fails, inspect the bin before trying again.
5. **Import SRT** and **Confirm** bring a selected SRT into the project root. Duplicate root names are rejected. Place the imported item on the desired caption track yourself. No auto-save, caption replacement or source media changes. Cancel or select another action to disarm.

### Broadcast review in 0.2

- **Check range** selects the first invalid start or overshooting SRT end after frame rounding. TXT checks starts only. Resolve out-of-range open items before copying. All times are relative to sequence start. The +seconds readout is the sequence origin in elapsed seconds, not SMPTE timecode. Convert absolute inputs first.
- **Save review** writes a private JSON with project and sequence IDs, track counts, timing, a local input checksum, selection and decisions. No dialogue or paths are stored. Reopen the same saved project and sequence, connect, reload the same file, then **Resume**. This replaces in-memory decisions. Save before switching lists. A changed source file or sequence context may prevent restore. Checksums cannot detect every change. Keep JSON local.
- macOS 26.0.2 field test on a 29.97 fps project copy with some offline media and a missing font. Matched frames 30, 3596 and 32103. Reloaded decisions after reopening. A test caption retained both boundaries after cloning with two markers. Separate 23.976, 29.97 and 59.94 fps fixtures with nonzero starts matched all 12 seeks. Windows, picture/audio sync and direct caption replacement remain unverified.

Rebuild with `python3 scripts/studio26.py` and test with `node --test tests/*.test.js`.

## 한국어 안내

[설치 파일](https://github.com/EditNerdMan/premiere-caption-check/raw/refs/heads/main/packages/studio26/Caption-Studio-26-0.2.0.ccx)을 Creative Cloud Desktop으로 여세요. Premiere 26.x에서 창 → UXP 플러그인 → EditNerdMan Caption Studio 26 → Caption Studio 26을 선택합니다.

- 연습용 프로젝트를 저장하고 영상이 있는 시퀀스에서 **연결**을 누르세요. 영상·오디오·캡션 트랙 수와 프레임 속도를 확인합니다. **예시 → 다음 → 이동**으로 2.8초를 확인하세요. **복귀**는 연결할 때의 재생 위치로 돌아갑니다.
- UTF-8 SRT, [Caption Review](https://editnerdman.github.io/caption-tools/check.html#diff)의 전달용·미해결 TXT, [Translate QC](https://editnerdman.github.io/caption-tools/check.html#translate)의 전체·검토 요청 TXT를 지원합니다. 개인용 JSON은 지원하지 않습니다. SRT 검사 기준은 초당 12자입니다. 0초를 시퀀스 시작으로 보고 가장 가까운 프레임에 맞춥니다. 수정본 시작 시각을 우선하고 삭제 항목은 원본 시각, 번역 검수는 대응 구간 시작을 사용합니다.
- 승인·수정·보류·미검토 결정을 바꾸고 목록 교체나 종료 전에 **기록**으로 순번·시각·상태를 TSV에 내보내세요. 자동 저장과 TSV 재입력은 지원하지 않습니다.
- **복제 + 마커 → 실행**으로 미검토·수정 필요·보류 1~250건을 복제 시퀀스에 표시합니다. 원본에는 마커를 쓰지 않습니다. 복제와 마커는 두 단계여서 오류가 나면 프로젝트 빈에 복제본이 남았는지 먼저 확인하세요. 시퀀스 길이가 같은 편집은 감지하지 못할 수 있으므로 시각을 대조하세요.
- **SRT 가져오기 → 실행**은 수정본을 프로젝트 루트 빈에 추가합니다. 기존 캡션을 덮어쓰지 않으며 트랙 배치는 편집자가 결정합니다. 프로젝트 저장은 수동입니다.

### v0.2 방송 검토

- **범위 검사**는 프레임 반올림 후 시퀀스를 벗어나는 첫 항목을 선택합니다. SRT는 시작과 종료, TXT는 시작만 검사합니다. 미해결 항목이 범위를 벗어나면 마커 복제를 중단합니다. 화면의 +초는 시작점의 경과 초입니다. 절대 타임코드를 쓴 파일은 먼저 시퀀스 기준 상대 시간으로 바꾸세요.
- **검토 저장**으로 선택 위치와 판정을 개인용 JSON에 저장하세요. 같은 프로젝트와 시퀀스를 열고 연결한 뒤 같은 입력을 다시 열어 **검토 복원**을 누르면 현재 판정을 대체합니다. JSON에는 프로젝트와 시퀀스 식별자, 트랙 수, 시간 정보, 입력 체크섬이 포함됩니다. 자막 문장과 경로는 저장하지 않습니다. 파일이나 시퀀스가 바뀌면 복원이 차단될 수 있습니다. 같은 길이의 편집 등 모든 변경을 구별하지는 못합니다.
- macOS 26.0.2에서 29.97fps 방송 프로젝트 복제본의 30·3596·32103프레임 이동, 프로젝트 재열기 후 판정 복원, 마커 2개 추가 후 시험 캡션의 시작·종료 보존을 확인했습니다. 일부 미디어와 글꼴이 누락된 상태였습니다. 별도 23.976·29.97·59.94fps 영상에서 0이 아닌 시작점으로 12회 이동해 모두 일치했습니다. Windows와 영상·음성 싱크, 캡션 직접 교체는 미검증입니다.

# Caption Studio 26 · UXP preview 0.9.0

[Download CCX](https://github.com/EditNerdMan/premiere-caption-check/raw/refs/heads/main/packages/studio26/Caption-Studio-26-0.9.0.ccx) · [SHA-256](../packages/studio26/SHA256SUMS) · [Web tools](https://editnerdman.github.io/caption-tools/check-en.html)

Open the CCX with Creative Cloud Desktop. In Premiere Pro 26.x, open Window → UXP Plugins → EditNerdMan Caption Studio 26 → Caption Studio 26. Previous plugins stay installed. Choose a dedicated local output folder when prompted. There is no network permission.

### Local AI review · 0.9 preview

1. Load [draft](../examples/ai-draft.srt) via **QC SRT**, then [reference](../examples/ai-final.srt) via **Reference**. **Meaning ›** steps through warning signs at unique matching intervals. The example changes a headcount from 3 to 5. The detectors check numeric strings, common negation, question and intent cues, some names, speaker prefixes and large cuts. They cannot establish semantic equivalence. Verify the audio.
2. Press **Learn**. Open [new captions](../examples/ai-new.srt) with **SRT / Review / QC TXT**, then choose **AI review**. A local nearest-neighbour classifier compares instances of the same Korean filler in the same position. It uses features such as nearby sentence endings, caption length, reading speed and speaker labels. Missing labels can match. The display shows deletion votes among close examples. It takes at least two votes and two-thirds support. Only one unambiguous candidate is offered per cue.
3. Listen, then **Pick → Save SRT → Confirm**. No bulk selection in this view. AI review starts from the standard Korean checks. **Dialogue QC** remains a separate mode. No remote service or generative model is used. Samples remain in memory only. **Clear rules** discards them. Loading an older style profile replaces the trained model. Train again to use AI review.

**Evaluation.** Premiere 26.0.2 on macOS passed the synthetic warning, training, pick and SRT round trip. Separately, the offline test trained on three tracks of one episode. Across three other episodes, 459 cues matched unique boundaries after timing alignment. Both versions reproduced one of 43 edits through a standard Korean rule. The classifier made no extra suggestions. One large cut was flagged after seeing the reference. These alerts do not count as predictions. Two other episodes added 1,405 preservation checks. No gain in edit recall has been established.

### Dialogue QC · 0.8 preview

1. Open [draft](../examples/context-draft.srt) with **QC SRT**, then [reference](../examples/context-final.srt) with **Reference**. Press **Learn**. Open [a new SRT](../examples/context-new.srt) with **SRT / Review / QC TXT**, then choose **Dialogue QC**.
2. Listen before accepting any omission. **Context** shows adjacent cues. Check the gap in milliseconds and past omissions / observations. Use **Pick → Save SRT → Confirm** for a backup and revised file. Expand or scroll the panel to reach Confirm. Nothing is picked automatically and bulk selection is disabled.
3. **Save style → Confirm** writes only aggregate counts for a fixed list of Korean words at the start or end. **Clear rules → Load style → Dialogue QC** restores these counts. Loading replaces session rules. General pattern rules, speakers and full sentences are excluded. A zero Patterns badge refers to general rules only.

The tool considers a cut after two matching omissions and at least 50% support. It requires a matching speaker prefix on the relevant side and a gap of 0–1,200 ms. Two missing prefixes can match. It skips several risky forms including digits and common negations. This is a limited heuristic. Check names, meaning and speaker identity yourself.

**Evidence.** On Premiere 26.0.2 for Mac the synthetic example produced one selectable cut, verified backup and SRT output, and a repeatable profile round trip. Separately, offline testing with one training episode and six held-out episodes found no new contextual cuts. Both versions predicted 0 of 35 changes, with 8 unwanted suggestions across 4,888 unchanged cues. Four episodes tested preservation only. This preview has no demonstrated accuracy gain.

### Learn recurring edits · 0.7 preview

1. Choose [draft](../examples/pattern-draft.srt) under **QC SRT** and [approved example](../examples/pattern-final.srt) under **Reference**. Press **Learn**. The panel replaces the session rules using this pair only. Training counts cuts, additions, substitutions and spacing changes on unique, identical time intervals.
2. Open the [new example](../examples/pattern-review.srt) through **SRT / Review / QC TXT**. Choose **Patterns** and step through matches with **Flag ›**. The fraction shows supporting changes over matching contexts. Check the first spacing suggestion individually. The second number change is a hint only. Bulk selection is disabled in this view. Save selected changes before switching views or clearing rules.
3. **Clear rules** removes this session model and its pattern picks. Input and QC files remain open. No background training, network transfer or persistent model. Reports and batch QC use the ordinary rules.

The engine matches a unique span of up to three whole words at the same position (start, middle or end). It requires at least two examples and at least half of matching contexts. Only consistent spacing edits that pass the numeric and negation checks can be picked as learned edits. Check meaning and names against audio. Existing suggestions and protected terms take precedence.

**Independent evaluation.** Rules from three tracks of one earlier episode were pooled offline before scoring six other episodes. Of 6,583 paired cues, 6,364 were unchanged and had zero proposed edits in both versions. All 219 differences came from one episode. Neither version predicted any exactly. Three advisory flags included one changed cue. These are text comparisons of project versions, without full audio review. The panel handles one training pair at a time.

### Personal editing preferences · 0.6

1. Load a dialogue SRT and press **Korean**. **Keep lines** preserves line breaks by default and flags lines over 27 characters. **Dialogue** considers splitting a single line over 32 characters at punctuation or a candidate sentence ending. **Length** uses the earlier 26-character balancing rule. Existing multiline captions stay intact. Changing mode recalculates Korean suggestions and reference statistics. Confirm if prompted about selected edits. Delivery thresholds use the separate QC preset.
2. **Context** previews the preceding and following cues if speaker prefixes match and gaps are 0–1.2 seconds. Missing labels can match each other. Verify speakers against audio. No timestamps are shifted.
3. For a local glossary, open [example input](../examples/style-input.srt) via **QC SRT** and [example reference](../examples/style-reference.srt) via **Reference**. **Term draft** extracts repeated, consistent replacements from unique time pairs. Choose a private folder and confirm. Review the TSV before opening it with **Terms**. The file may contain private names. Never commit a personal TSV. Loading a glossary resets QC comparison. Test it on a different episode.
4. A candidate requires two occurrences with no contrary uses in the input. The two cues in each pair must differ by one word, with only a case change or one character changed in a same-length word of 2–24 Korean or Latin letters. The imported glossary can match substrings. Review every pick.

**Independent check** · The rules were frozen before evaluation. On three separate episodes with 3,518 reference cues, v0.5 suggested changing 56 and v0.6 Keep lines suggested changing 3. On another episode, 852 unique exact time pairs included 23 actual text differences. Neither version predicted any of the 23 exactly. These figures describe different tasks. Lower editing noise does not establish higher recall. No private terms or reference transfers were used for prediction.

### Delivery checks · 0.5

1. Select **QC SRT** and open the [sample](../examples/studio26-ko.srt). This check reads one SRT independently of your edit list. Switch Broadcast → Single → Fast or load [Rules JSON](../examples/studio26-rules.json). Use **Flag ›** in the QC section to step through findings. **CSV + HTML** writes new reports to a selected folder. Reports include times and counts and omit paths and dialogue.
2. **Reference** takes a second SRT from the same episode, cut and track. Try the [example reference](../examples/studio26-reference.srt). Only unique equal starts AND ends at millisecond precision are compared. Check both unmatched totals. Avoid combining speakers on overlapping tracks. A timestamp match alone cannot establish editorial identity.
3. **Use diff → Confirm** replaces the working list and any unsaved picks with the QC source and optional reference changes. Review the exact text. Use **Pick** or **Pick all edits**. **Restore picks** restores the selection from before the first bulk pick. **Save SRT → Confirm** writes a backup and edited copy. Unmatched cues and times stay untouched. No automatic track replacement. Changing rules or dictionary clears the QC comparison. Reopen the exported SRT to score it.

**Technical score** is the percentage of cues without a flag. One malformed, empty, overlapping, out-of-order or nonpositive cue can set STOP. Readability warnings set REVIEW. OK means no flags under the selected policy. The score excludes reference differences and cannot certify broadcast acceptance. Presets are editable workflow defaults.

| Preset | Characters/s | Characters/line | Lines | Duration in ms |
|---|---:|---:|---:|---:|
| Broadcast | 12 | 26 | 2 | 800–7000 |
| Single | 12 | 27 | 1 | 800–7000 |
| Fast | 17 | 32 | 2 | 600–7000 |

**Comparison** evaluates Korean suggestions before transfer. Same and falseAlarm count already matching cues left intact or changed. Correct, miss and wrong count exact fixes, omitted fixes and incorrect changes on differing cues. Precision = correct / all proposed changes among pairs. Recall = correct / differing pairs. Miss rate includes wrong fixes. False alarm rate = falseAlarm / already matching pairs. N/A means an empty denominator. Reference transfer does not earn prediction credit.

### Korean dialogue review · 0.4

1. Load [sample SRT](../examples/studio26-ko.srt), then **Terms** → [sample TSV](../examples/studio26-terms.tsv) → **Korean**. **Flag ›** cycles through candidates and warnings. The preview shows original and proposed endings and dialogue. **Pick** toggles an edit. Running a new analysis resets picks.
2. **Save SRT** → select a private output folder → **Confirm**. In Korean mode, this works without connecting a sequence. It saves an input backup and a UTF-8 edit with the same cue times, including existing overlaps. Review decisions and picks are separate. **Bin + marks** still requires a connected sequence and rejects unsafe timing.
3. **Batch** scans up to 100 selected SRT files sequentially, showing totals only. It counts every file selected, including alternate cuts. Failed files are excluded from cue totals. No batch writes. Use UTF-8, up to 10,000 cues and 2 million text characters per file.
4. Terms are optional and kept in memory. One phrase per line protects that spelling. A source, tab and replacement suggest a literal substitution, including within longer words. Longest match first, up to 200 entries. A blank dictionary clears the list. Use a local private file.

Suggestions use targeted Korean spelling and spacing rules plus balanced line breaks. Existing line breaks are kept. Review flags include more than 12 characters/s, lines over the mode limit and repeated words. Thresholds are review defaults. Inspect speaker turns and timing against the audio. No transcription or automatic retiming. Formatted or multi-speaker lines may be skipped.

**Field check** · Premiere 26.0.2 on macOS matched the local engine on 13 distinct files including alternate edits and transcript drafts. 3,028 cues yielded 201 candidate cues, with 195 wraps and 7 spelling/spacing hits including one shared cue. These counts measure workload, not correction accuracy.

### Sequence review

1. Save a test project with a nonempty active sequence. **Connect** captures the project and sequence IDs, track counts, timeline duration, frame rate and return position. **Demo** has cues at 1.0 and 2.8 seconds. Select Next, then Go. At 25 fps the second cue lands on frame 70. Return restores the captured position.
2. Open a UTF-8 SRT (12 characters/s check), Caption Review team or unresolved TXT, or Caption Translate QC full or requests TXT. Use the current web report format, not private work JSON. Review uses the revised start, falling back to the original on deletion. Translation checks use the group start. All times are elapsed from sequence start. Check sync before marking. A different sequence, duration or track count requires reconnecting. Same-length edits cannot be detected reliably.
3. Mark individual entries Approved, Fix, Hold or Pending. Export a TSV of list position, start milliseconds and current decision before changing lists or closing. TSV is for handoff only. Use **Save review** to keep decisions.
4. **Copy + markers**, then **Confirm**, creates one sequence copy and adds one-frame comment markers for 1–250 pending, fix or hold entries. The source remains active. Look in the project bin for the copy. Existing markers may also be inherited. The copy and marker actions are separate transactions. If verification fails, inspect the bin before trying again.
5. **Import SRT** and **Confirm** bring a selected SRT into the project root. Duplicate root names are rejected. Place the imported item on the desired caption track yourself. No auto-save, caption replacement or source media changes. Cancel or select another action to disarm.

### Selective SRT editing in 0.3.1

1. Connect to a saved sequence. Load a UTF-8 SRT or use **Demo**. Choose **Suggest** for spacing cleanup and trimming overlapping ends to the next start. **Compare SRT** accepts an alternate file with the same cue count and starts. Review end times and text with Prev and Next. Pick individual edits. New proposals reset picks. Review JSON saves decisions only.
2. **Save SRT** writes an input text backup and a numbered UTF-8 edit in a chosen folder. **Bin + marks** also imports the edit into the project bin and puts a marker per pick on a sequence copy. Confirm once. Select 1–250 edits. Overlaps, zero-frame cues and out-of-range edits block output. If existing captions overlap the output or cannot be read, use Save SRT. After a partial failure inspect the folder, bin and sequences before retrying.
3. Open the copy and drag the edited SRT onto a new caption track using source timecode. Keep the edited file in place. Reconnect and press **Check CC** to compare the selected edit or a loaded SRT with the best matching single track. Counts are based on rounded start/end frame pairs. Extra cues are listed separately. Check text, styling and dialogue sync yourself. The panel never overwrites a caption track.
4. macOS 26.0.2 field check on a local copy of a finished 29.97 fps program with online video and stereo audio. Two demo cues met at frame 84 after repair. Reopening matched both intervals with zero extras. The overlap guard stopped a second staging attempt.

### Broadcast review in 0.2

- **Check range** selects the first invalid start or overshooting SRT end after frame rounding. TXT checks starts only. Resolve out-of-range open items before copying. All times are relative to sequence start. The +seconds readout is the sequence origin in elapsed seconds, not SMPTE timecode. Convert absolute inputs first.
- **Save review** writes a private JSON with project and sequence IDs, track counts, timing, a local input checksum, selection and decisions. No dialogue or paths are stored. Reopen the same saved project and sequence, connect, reload the same file, then **Resume**. This replaces in-memory decisions. Save before switching lists. A changed source file or sequence context may prevent restore. Checksums cannot detect every change. Keep JSON local.
- macOS 26.0.2 field test on a 29.97 fps project copy with some offline media and a missing font. Matched frames 30, 3596 and 32103. Reloaded decisions after reopening. A test caption retained both boundaries after cloning with two markers. Separate 23.976, 29.97 and 59.94 fps fixtures with nonzero starts matched all 12 seeks. Windows, picture/audio sync and direct caption replacement remain unverified.

Rebuild with `python3 scripts/studio26.py` and test with `node --test tests/*.test.js`.

## 한국어 안내

[설치 파일](https://github.com/EditNerdMan/premiere-caption-check/raw/refs/heads/main/packages/studio26/Caption-Studio-26-0.9.0.ccx)을 Creative Cloud Desktop으로 여세요. Premiere 26.x에서 창 → UXP 플러그인 → EditNerdMan Caption Studio 26 → Caption Studio 26을 선택합니다.

- 연습용 프로젝트를 저장하고 영상이 있는 시퀀스에서 **연결**을 누르세요. 영상·오디오·캡션 트랙 수와 프레임 속도를 확인합니다. **예시 → 다음 → 이동**으로 2.8초를 확인하세요. **복귀**는 연결할 때의 재생 위치로 돌아갑니다.
- UTF-8 SRT, [Caption Review](https://editnerdman.github.io/caption-tools/check.html#diff)의 전달용·미해결 TXT, [Translate QC](https://editnerdman.github.io/caption-tools/check.html#translate)의 전체·검토 요청 TXT를 지원합니다. 개인용 JSON은 지원하지 않습니다. SRT 검사 기준은 초당 12자입니다. 0초를 시퀀스 시작으로 보고 가장 가까운 프레임에 맞춥니다. 수정본 시작 시각을 우선하고 삭제 항목은 원본 시각, 번역 검수는 대응 구간 시작을 사용합니다.
- 승인·수정·보류·미검토 결정을 바꾸고 목록 교체나 종료 전에 **기록**으로 순번·시각·상태를 TSV에 내보내세요. 자동 저장과 TSV 재입력은 지원하지 않습니다.
- **복제 + 마커 → 실행**으로 미검토·수정 필요·보류 1~250건을 복제 시퀀스에 표시합니다. 원본에는 마커를 쓰지 않습니다. 복제와 마커는 두 단계여서 오류가 나면 프로젝트 빈에 복제본이 남았는지 먼저 확인하세요. 시퀀스 길이가 같은 편집은 감지하지 못할 수 있으므로 시각을 대조하세요.
- **SRT 가져오기 → 실행**은 수정본을 프로젝트 루트 빈에 추가합니다. 기존 캡션을 덮어쓰지 않으며 트랙 배치는 편집자가 결정합니다. 프로젝트 저장은 수동입니다.

### v0.9 로컬 AI 교정 시험판

1. **납품 SRT**로 [초안](../examples/ai-draft.srt)을, **기준본 대조**로 [확정본](../examples/ai-final.srt)을 여세요. **의미 변화 ›**에서 예제의 3명과 5명 차이를 확인합니다. 시작과 종료가 양쪽에서 유일하게 일치하는 자막만 봅니다. 수치·부정·질문·의도 표현·일부 명칭·화자 표시·큰 폭의 축약을 규칙으로 표시합니다. 경고가 없어도 실제 의미와 원음은 직접 확인하세요.
2. **패턴 학습** 후 **SRT / Review / QC TXT**에서 [새 자막](../examples/ai-new.srt)을 열고 **AI 교정**을 누릅니다. 패널은 한 쌍씩 학습합니다. 최근접 이웃 분류기가 같은 위치의 같은 응답어를 대상으로 인접 문장 종결 형태, 길이, 읽기 속도, 화자 표시 등을 비교합니다. 표시가 없으면 화자가 달라도 이웃으로 볼 수 있습니다. 유사 사례 중 생략이 2건 이상이면서 3분의 2 이상이고 후보가 하나일 때만 제안합니다.
3. 원음을 듣고 **선택 → SRT 저장 → 폴더 선택 → 실행**으로 저장합니다. 전체 선택은 꺼져 있습니다. AI 교정은 기본 말자막 규칙과 함께 작동하며 기존 문맥 교정과 별도입니다. 외부 전송이나 생성형 모델 호출은 없습니다. 학습 사례는 세션에만 유지됩니다. **학습 지우기**나 기존 성향 불러오기로 사라지며 AI 교정에는 재학습이 필요합니다.

Mac Premiere 26.0.2에서 가상 예제로 경고·학습·선택·저장을 검증했습니다. 별도 오프라인 검수에서는 이전 한 회차의 세 트랙을 합쳐 학습하고 다른 세 회차의 시간 일치 459쌍을 대조했습니다. 실제 변경 43건 중 두 버전이 기본 표기 규칙으로 1건을 맞혔고 신규 분류기 제안은 없었습니다. 확정본을 본 뒤 표시한 축약 경고 한 건은 예측에서 제외했습니다. 다른 두 회차에서 보존 1,405건을 추가 검사했습니다. 예측률 향상은 확인되지 않았습니다.

### v0.8 문맥 교정 시험판

1. **납품 SRT**에서 [가상 초안](../examples/context-draft.srt), **기준본 대조**에서 [확정본](../examples/context-final.srt)을 열고 **패턴 학습**을 누릅니다. **SRT / Review / QC TXT**에서 [새 예제](../examples/context-new.srt)를 열고 **문맥 교정**을 누릅니다.
2. **앞뒤 대사**와 원음을 확인하세요. 간격은 밀리초로, 분수는 과거 생략 횟수와 해당 위치의 출현 횟수로 표시됩니다. **선택 → SRT 저장 → 폴더 선택 → 실행**으로 백업과 수정본을 만듭니다. 실행 버튼이 가려지면 패널을 늘리거나 아래로 스크롤하세요. 자동 선택과 전체 선택은 꺼져 있습니다.
3. **성향 저장 → 실행**으로 정해진 응답어의 위치별 횟수만 JSON에 저장합니다. **학습 지우기 → 성향 열기 → 문맥 교정**으로 다시 확인합니다. 불러오면 기존 세션 규칙이 교체됩니다. 일반 패턴과 화자명, 문장 원문은 저장하지 않습니다. 패턴 검토 숫자 0은 일반 규칙이 없다는 뜻입니다.

같은 위치에서 2회 이상, 절반 이상 생략된 표현을 봅니다. 해당 방향 이웃의 화자 표시가 같고 간격이 0~1,200ms일 때만 생략을 검토합니다. 숫자와 일부 부정 표현 등은 제외합니다. 두 화자 표시가 모두 비어 있어도 일치하므로 실제 발화와 이름, 의미를 확인하세요.

**검증 범위** · Mac Premiere 26.0.2에서 가상 예제의 제안 한 건 선택, 백업·수정본 저장, 성향 재사용을 확인했습니다. 별도 오프라인 검수에서는 한 회차로 학습하고 다른 6개 회차를 대조했습니다. 그중 4개는 보존 검사만 했습니다. 새 문맥 생략 제안은 0건이었습니다. 두 버전 모두 실제 변경 35건 중 적중 0건, 동일 4,888건 중 불필요한 제안 8건으로 성능 개선이 확인되지 않았습니다.

### v0.7 교정 패턴 학습 시험판

1. **납품 SRT**에서 [가상 초안](../examples/pattern-draft.srt), **기준본 대조**에서 [가상 확정본](../examples/pattern-final.srt)을 열고 **패턴 학습**을 누릅니다. 시각이 양쪽에서 한 번씩만 등장하고 시작과 끝이 같은 문구를 대조합니다. 다시 학습하면 현재 한 쌍으로 규칙을 교체합니다.
2. **SRT / Review / QC TXT**로 [새 검토 예제](../examples/pattern-review.srt)를 열고 **패턴 검토 → 후보 ›**로 이동합니다. 분수는 같은 위치에 해당 표현이 나온 횟수 중 같은 교정을 한 횟수입니다. 첫 자막은 띄어쓰기를 개별 선택할 수 있고 두 번째 숫자 변경은 검토만 가능합니다. 전체 선택은 비활성화됩니다.
3. 화면을 바꾸거나 **학습 지우기**를 누르기 전에 선택한 수정안을 저장하세요. 학습을 지우면 패턴과 해당 선택이 사라지고 입력과 대조 파일은 열려 있습니다. 패턴은 세션 메모리에만 남습니다. 보고서와 일괄 검사는 기존 규칙을 사용합니다.

문장 처음·중간·끝에서 한 번만 등장한 최대 세 어절을 봅니다. 같은 교정이 두 번 이상이고 해당 문맥의 절반 이상이면 검토 후보로 삼습니다. 일관된 띄어쓰기 변경 중 숫자·부정 표현 검사를 통과한 경우만 학습 제안을 선택할 수 있습니다. 기존 제안과 보호어를 우선하며 의미와 이름은 원음으로 확인하세요.

별도 6개 회차 검수에서는 이전 한 회차의 세 트랙을 오프라인에서 합쳐 학습했습니다. 패널은 한 번에 한 쌍을 학습합니다. 대조한 6,583건 중 원문 동일 6,364건에서 두 버전 모두 수정 제안이 없었습니다. 한 회차에서 나온 변경 219건은 두 버전 모두 예측하지 못했습니다. 검토 알림 3건 중 1건만 실제 변경과 겹쳤습니다. 편집본 간 문구 대조 결과이며 전편 청취는 포함하지 않았습니다.

### v0.6 개인 편집 설정

1. 파일을 열고 **말자막**을 누릅니다. 기본값 **줄 유지**는 기존 한 줄을 보존하며 27자 초과를 경고합니다. **대화형**은 32자를 넘는 문장에서 문장부호나 종결 표현을 기준으로 두 줄을 제안합니다. **길이 기준**은 이전 26자 기준의 균형 분절입니다. 기준을 바꾸면 말자막 제안과 기준본 대조 통계를 다시 계산합니다. 납품 QC의 글자 수 기준은 별도입니다.
2. **앞뒤 대사**는 화자 표시가 같고 간격이 0~1.2초인 이웃 문구를 보여 줍니다. 양쪽에 화자 표시가 없을 때는 실제 음성으로 확인하세요. 시각이나 화자 구분을 자동 변경하지 않습니다.
3. **납품 SRT**로 [가상 초안](../examples/style-input.srt)을, **기준본 대조**로 [가상 기준본](../examples/style-reference.srt)을 엽니다. **사전 후보**에서 개인 폴더를 고르고 실행합니다. 자동 적용되지 않으므로 TSV를 검토한 뒤 **사전**으로 불러오세요. 개인 이름이 들어갈 수 있으므로 공개하지 마세요.
4. 동일 시각에서 한 단어만 바뀌고 입력 전체에서 두 번 이상 예외 없이 같은 표기로 고쳐진 경우만 후보로 추립니다. 길이가 같은 한글·영문 2~24자 중 대소문자 차이나 한 글자 변경만 허용합니다. 불러온 사전은 긴 단어 일부에도 적용될 수 있습니다. 다른 회차에서 검토하세요.

개발 후 규칙을 고정해 별도 3개 회차의 기준 문구 3,518건을 보존 검사했습니다. 불필요한 제안은 56건에서 3건으로 줄었습니다. 별도 다른 회차의 시간 일치 852건 중 실제 변경 문구 23건은 두 버전 모두 예측하지 못했습니다. 자동 교정 성능에 개인 사전과 기준 문구 복사 결과를 포함하지 않았습니다.

### v0.5 방송 납품 검수

1. **납품 SRT**로 [가상 원본](../examples/studio26-ko.srt)을 엽니다. 편집 목록과 별도로 검사합니다. Broadcast·Single·Fast를 순환하거나 [기준 JSON](../examples/studio26-rules.json)을 엽니다. 초당 글자 수, 줄 길이, 줄 수, 최소·최대 시간(밀리초)을 지정합니다. **경고 ›**는 문제 순회, **CSV + HTML**은 문구·경로를 제외한 보고서 저장입니다.
2. **기준본 대조**로 같은 회차·편집본·트랙의 [기준 자막](../examples/studio26-reference.srt)을 선택합니다. 양쪽에서 시작과 끝이 밀리초까지 같고 한 번씩만 나온 구간을 비교합니다. 양쪽 미대조 수를 확인하세요. 시간이 같아도 화자와 내용은 직접 확인해야 합니다.
3. **차이 검토 → 실행**은 기존 편집 목록과 미저장 선택을 교체합니다. 기준 문구와 원문을 확인한 뒤 개별 선택 또는 **제안 전체 선택**을 누릅니다. **선택 복원**은 일괄 선택 전 상태로 돌아갑니다. **SRT 저장 → 실행**으로 백업과 수정본을 만듭니다. 미대조 항목과 시작·종료 시간은 유지됩니다. 사전이나 검수 기준을 변경하면 대조 결과가 초기화됩니다. 출력본은 다시 열어 검사합니다.

점수는 시간·표시 기준에 경고가 없는 항목의 비율입니다. 형식 오류, 빈 문구, 겹침, 역순, 길이 오류가 있으면 STOP, 가독성 경고가 있으면 REVIEW입니다. OK도 송출 승인을 뜻하지 않습니다. 기준 문구 차이는 점수와 별도로 집계합니다.

교정 성능은 기준 문구를 가져오기 전 자동 제안으로 계산합니다. 정밀도는 제안 중 기준과 정확히 맞은 비율, 재현율은 문구가 다른 항목 중 정확히 고친 비율입니다. 오탐률은 일치하던 문구 중 변경을 제안한 비율입니다. 누락률은 틀리게 고친 경우도 포함합니다. 분모가 없으면 N/A입니다.

### v0.4 말자막 교정

1. [가상 예제 SRT](../examples/studio26-ko.srt)를 열고 **사전**에서 [예제 TSV](../examples/studio26-terms.tsv)를 선택한 뒤 **말자막**을 누릅니다. **후보 ›**로 교정안과 경고를 순회하고 전후 문구를 비교해 **선택**합니다. 새 분석을 실행하면 선택은 초기화됩니다.
2. **SRT 저장 → 출력 폴더 선택 → 실행**으로 백업과 수정본을 만듭니다. 말자막 모드는 시퀀스에 연결하지 않아도 됩니다. 원래 겹침을 포함해 모든 자막의 시작과 종료를 보존합니다. **빈 + 마커**는 시퀀스 연결과 시간 검사를 거칩니다.
3. **일괄 검사**는 한 번에 SRT 최대 100개를 순서대로 읽어 통계만 표시합니다. 편집본별로 집계하며 실패한 파일의 항목은 합계에서 제외합니다. 파일당 UTF-8, 1만 건과 200만 문자 이내를 지원합니다.
4. 사전은 한 줄에 보호어 하나 또는 원문과 교정어를 탭으로 구분해 최대 200개까지 작성합니다. 긴 표현이 우선이며 단어 일부에도 적용될 수 있습니다. 빈 파일을 불러오면 초기화됩니다. 개인 사전은 로컬에서만 사용하세요.

일부 표기·띄어쓰기와 한 줄 자막의 분절을 제안합니다. 초당 12자 초과, 설정한 한 줄 길이 초과, 같은 말의 반복은 검토 신호입니다. 발화 의미와 화자, 노출 시간은 직접 확인하세요. 음성 전사와 시간 자동 변경은 하지 않습니다.

macOS Premiere 26.0.2에서 편집본·전사 초안을 포함한 서로 다른 13개 파일을 검사했습니다. 3,028건 중 수정 후보는 201건입니다. 표기 7건과 줄바꿈 195건 중 1건이 중복됩니다. 이 수치는 교정 정확도를 뜻하지 않습니다.

### v0.3.1 자막 선택 수정

1. 저장한 시퀀스에 연결해 UTF-8 SRT 또는 **예시**를 엽니다. **자동 제안**은 공백을 정리하고 겹치는 끝을 다음 시작에 맞춥니다. **수정본 비교**는 자막 수와 시작 시간이 같은 다른 SRT를 받습니다. 각 항목의 종료 시각과 문구를 보고 **선택**하세요. 새 제안을 만들면 선택은 초기화됩니다. 검토 JSON에는 수정 선택이 저장되지 않습니다.
2. **SRT 저장**은 선택한 폴더에 입력 텍스트 백업과 수정본을 만듭니다. **빈 + 마커**는 수정본을 빈에 가져오고 복제 시퀀스에 선택 수만큼 마커를 추가합니다. 1~250건을 선택하고 실행하세요. 겹침, 0프레임 길이, 범위 초과는 먼저 해결하세요. 기존 캡션과 겹치거나 트랙을 읽지 못하면 SRT 저장만 사용하세요. 중간에 실패한 경우 폴더·빈·시퀀스를 먼저 확인하세요.
3. 복제 시퀀스를 열고 수정 SRT를 새 캡션 트랙에 직접 끌어 놓아 소스 시간 코드를 적용합니다. 수정 파일은 이동하지 마세요. 다시 연결하고 **배치 대조**로 선택 결과 또는 불러온 SRT와 가장 잘 맞는 트랙 하나의 시작·종료 프레임을 비교합니다. 추가 항목 수는 별도로 표시됩니다. 문구·스타일·대사 싱크는 직접 확인하세요. 기존 캡션을 덮어쓰지 않습니다.
4. macOS 26.0.2에서 영상·음성이 연결된 29.97fps 방송 완성본 복사본으로 확인했습니다. 시험 자막 2건의 경계가 84프레임에 맞았고 재열기 후 시간 일치 2건, 추가 0건이었습니다. 같은 구간 재반영은 차단됐습니다.

### v0.2 방송 검토

- **범위 검사**는 프레임 반올림 후 시퀀스를 벗어나는 첫 항목을 선택합니다. SRT는 시작과 종료, TXT는 시작만 검사합니다. 미해결 항목이 범위를 벗어나면 마커 복제를 중단합니다. 화면의 +초는 시작점의 경과 초입니다. 절대 타임코드를 쓴 파일은 먼저 시퀀스 기준 상대 시간으로 바꾸세요.
- **검토 저장**으로 선택 위치와 판정을 개인용 JSON에 저장하세요. 같은 프로젝트와 시퀀스를 열고 연결한 뒤 같은 입력을 다시 열어 **검토 복원**을 누르면 현재 판정을 대체합니다. JSON에는 프로젝트와 시퀀스 식별자, 트랙 수, 시간 정보, 입력 체크섬이 포함됩니다. 자막 문장과 경로는 저장하지 않습니다. 파일이나 시퀀스가 바뀌면 복원이 차단될 수 있습니다. 같은 길이의 편집 등 모든 변경을 구별하지는 못합니다.
- macOS 26.0.2에서 29.97fps 방송 프로젝트 복제본의 30·3596·32103프레임 이동, 프로젝트 재열기 후 판정 복원, 마커 2개 추가 후 시험 캡션의 시작·종료 보존을 확인했습니다. 일부 미디어와 글꼴이 누락된 상태였습니다. 별도 23.976·29.97·59.94fps 영상에서 0이 아닌 시작점으로 12회 이동해 모두 일치했습니다. Windows와 영상·음성 싱크, 캡션 직접 교체는 미검증입니다.

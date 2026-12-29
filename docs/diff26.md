# Caption Diff 26 Preview · 자막 변경점 비교

[Try Lab 0.2.0 for shifted exports and repeated dialogue](#lab26) · [시간 이동과 반복 대사 비교](#lab26)

[Compare in the browser](https://editnerdman.github.io/caption-tools/check-en.html#diff) · [웹에서 변경점 분석](https://editnerdman.github.io/caption-tools/check.html#diff)

For split and merge detection, choose **Try a sample** in the browser or use the grouped CLI report below. The downloadable Premiere 26 panels compare exported SRTs with a smaller set of change types.

[Open the gap sample](https://editnerdman.github.io/caption-tools/check-en.html?sample=gap#diff) and check whether the 120 ms gap stays visible with the review filter on. [Share your result in a public GitHub issue](https://github.com/EditNerdMan/premiere-caption-check/issues/new?template=caption-diff.md). Use fictional examples only. Leave out files, screenshots and reports.

[공백 예시](https://editnerdman.github.io/caption-tools/check.html?sample=gap#diff)에서 검토 구간만 봐도 120ms 공백이 보이나요? [GitHub 공개 이슈에 결과를 남겨 주세요](https://github.com/EditNerdMan/premiere-caption-check/issues/new?template=caption-diff.md). 가상 예시만 사용하고 파일, 화면 캡처, 보고서는 올리지 마세요.

**0.1.1 · Independent preview for Premiere Pro 2026**  
[Download CCX](../packages/preview26/Caption-Diff-26-Preview-0.1.1.ccx) · [SHA-256](../packages/preview26/SHA256SUMS) · [Original](../examples/before-en.srt) · [Revision](../examples/after-en.srt)

Choose **Download raw file** on the CCX page. Verify the checksum and review the third-party installation prompt in Creative Cloud Desktop. This preview uses a separate plug-in ID. Keep the stable Caption Check panel installed. No network access is requested. If plug-ins are restricted, use the local command below.

In **Window → UXP Plugins**, open **Caption Diff 26 Preview**. Choose **Original**, then **Revision**. Switch to English or use Tab and Return. **Demo** replaces the current selection with fictional captions. **Clear** drops the input and report from the panel. Up to three changes appear per page.

The included English pair has three cues. Cue 2 starts 200 ms later and ends 700 ms later. Two other cues are unchanged. Positive values mean later. Numbers indicate file order, not SRT IDs.

## What was checked

On macOS with Premiere Pro 26.0.2, the preview installed alongside Caption Check. Both sample files were opened using the real UXP picker. Korean and English views displayed the same cue number and offsets. Windows, other host versions and production workloads are unverified. This preview reads exported SRT files. It cannot change a sequence or write back to an SRT.

## Compare three versions · 세 버전 비교

**Caption Timeline** · Select a bar to highlight its report entry. Each pair of tracks shows the two sides of an edit on the same SRT clock. The scale fits the displayed changes. A notch marks a reported internal gap. Click again to cycle overlapping entries, or use the report navigation below. Narrow changes have a minimum display width. Check exact times in the report. Summary mode and empty results hide the timeline.

**자막 변경 타임라인** · 막대를 선택하면 보고서의 해당 항목이 강조됩니다. 단계마다 수정 전후를 같은 SRT 눈금에 맞추고 표시된 변경 구간에 맞춰 확대합니다. 막대 안의 틈은 보고서가 감지한 중간 공백입니다. 겹친 항목은 반복 클릭하거나 보고서 아래 이동 버튼으로 확인하세요. 짧은 막대는 선택할 수 있게 넓혀 표시하므로 정확한 시각은 보고서에서 확인하세요. 요약 모드와 변경 내역이 없는 경우에는 타임라인이 숨겨집니다.

[Try three versions](https://editnerdman.github.io/caption-tools/check-en.html?sample=stages#diff) to see a 120 ms gap appear in the first edit and disappear in the second.

Choose the original and the final revision in the two main file slots. Select **Intermediate SRT (optional)** in Caption Diff, then **Analyze selected files**. **Remove intermediate** keeps the other files for a direct comparison. The separate issue-count checker above always uses just the two main files.

[세 버전 비교 실습](https://editnerdman.github.io/caption-tools/check.html?sample=stages#diff)에서 1단계에 생긴 120ms 공백이 2단계에서 어떻게 없어지는지 확인하세요.

위쪽의 원본과 수정본 칸에는 처음과 마지막 파일을 넣고, Caption Diff의 **중간본 SRT**에 중간 파일을 넣어 **선택 파일 분석**을 누르세요. **중간본 빼기**로 두 파일 비교로 돌아갈 수 있습니다. 위쪽 건수 비교는 원본과 수정본만 사용합니다.

```sh
node scripts/caption-diff.cjs --stages --report=en examples/groups-original.srt examples/groups-gap.srt examples/groups-revision.srt
node scripts/caption-diff.cjs --stages --report=ko --review-only examples/groups-original.srt examples/groups-gap.srt examples/groups-revision.srt
```

The CLI takes original, intermediate and final files in chronological order. Each stage uses grouping. Without a language flag, JSON has two ordered reports under `stages`. Exit 3 means either stage needs review. An input error returns 2 with no partial report. Both stages use the same view. Report entry numbers continue across stages, while cue numbers refer to the named file.

명령줄 파일 순서는 원본, 중간본, 최종본입니다. 두 단계 중 하나라도 검토 구간이 있으면 종료 코드는 3입니다. 입력 오류는 2이며 일부 결과만 출력하지 않습니다. 같은 자막이 두 번 바뀔 수 있어 두 단계의 개수를 더하면 최종 변경 건수와 다를 수 있습니다. 단계별 비교는 웹과 명령줄에서 사용할 수 있습니다.

## Local text report · 한영 자막 검토 보고서

| Browser report · 웹 보고서 | CLI option · 명령줄 옵션 | Gap sample · 공백 예시 |
| --- | --- | --- |
| All changes · 전체 변경 | `--report=en` or `--report=ko` | 120 ms gap and one merge · 120ms 공백과 병합 1건 |
| Show review ranges only · 검토 구간만 보기 | Add `--review-only` | Full counts and gap details · 전체 집계와 공백 상세 |
| Summary without cue numbers or times · 자막 번호와 시각을 뺀 요약 | Add `--summary` | Counts and reasons · 집계와 검토 사유 |

Try the same gap sample locally with Node.js 24. Swap `en` for `ko` for Korean. For the other views, replace `--summary` with `--review-only` or leave it out.

같은 공백 예시를 로컬에서 확인하려면 저장소 루트에서 아래 명령을 실행하세요. 한국어는 `--report=ko`를 사용합니다.

```sh
node scripts/caption-diff.cjs --report=en --summary examples/groups-original.srt examples/groups-gap.srt
```

Two more examples to try with Node.js 24 follow.

```sh
node scripts/caption-diff.cjs --report=ko --review-only examples/shift-original.srt examples/shift-edges.srt
node scripts/caption-diff.cjs --report=en examples/groups-original.srt examples/groups-overlap.srt
```

Choose one language. Text reports automatically include grouping and SRT times. The Korean example isolates a trim after a 30-second shift. The English example shows a 120 ms overlap and a merge. Exit code 3 means the report is ready and contains ranges to review. Use `--summary` for counts or `--review-only` for flagged details with full totals. Without a language option the CLI still prints JSON.

한국어는 `--report=ko`, 영어는 `--report=en`을 사용하세요. 분할·병합과 시각 정보가 자동으로 포함됩니다. `--review-only`를 붙이면 전체 집계 아래에 검토할 구간만 표시합니다. `--summary`는 건수만 요약합니다. 세 예제의 종료 코드 3은 검토할 구간이 있다는 뜻입니다. 보고서에는 대사와 파일 경로가 포함되지 않으며 입력 파일은 변경되지 않습니다.

Run `node scripts/caption-diff.cjs --help` for a working example. Use `--` before both paths if either filename begins with a hyphen. Options after this separator are treated as literal paths.

한국어 도움말과 예제는 `node scripts/caption-diff.cjs --report=ko --help`로 확인하세요. 파일명이 하이픈으로 시작하면 옵션을 먼저 쓰고 두 경로 앞에 `--`를 넣으세요.

### When the comparison stops · 비교가 중단될 때

Exit 2 leaves stdout empty. For an input error, read stderr for the affected side and the first invalid cue position, when available. For example, **Revision #2** means the second block in the revised file, even if its SRT label is 99. Fix the timestamp or duration and run the same command again. Use `--report=ko` for Korean diagnostics.

입력 오류로 종료 코드 2가 나오면 보고서 대신 표준 오류에서 원본·수정본과 오류 원인을 확인하세요. **수정본 #2**는 SRT에 적힌 번호와 관계없이 수정본의 두 번째 자막입니다. 시각 형식이나 종료 시각을 고친 뒤 같은 명령을 다시 실행하세요. 파일 경로와 대사는 오류 안내에 표시되지 않습니다.

### Checking a heavy recut · 분량을 크게 바꾼 경우

If additions plus removals reach 50 and account for at least a quarter of the two cue counts combined, the browser and CLI text report suggest a spot check. This is a heuristic. A review count of zero does not establish that every match is correct. Compare consecutive exports and listen at the start, middle and end. The hint leaves JSON counts and exit codes unchanged.

추가와 삭제의 합이 50개 이상이면서 두 파일의 전체 자막 수 합계의 25% 이상이면 웹과 명령줄 텍스트 보고서에 안내가 표시됩니다. 검토 구간이 0건이어도 매칭이 모두 정확하다는 뜻은 아닙니다. 원본과 최종본 사이에 중간본이 있다면 차례대로 비교하고 처음·중간·끝에서 원음과 대조하세요. 이 기준은 점검을 권하는 기준이며 JSON 집계와 종료 코드는 그대로입니다.

## Local JSON report

With Node.js 24, from the repository root run

```sh
node scripts/caption-diff.cjs examples/before-en.srt examples/after-en.srt
```

Use `--summary` before the paths for counts only. Reports omit file paths and dialogue. Exit 0 means comparison completed, 2 indicates invalid input and 3 means some ranges need manual review. Use plain UTF-8 SRT with valid durations and up to 10,000 cues and 2 million UTF-16 units per file.

## How matching works

Unique text in order anchors the alignment. In between, ordered matching favors equal wording and nearby timing. Repeated dialogue, reordered cues, rewrites and split or merged captions can have multiple interpretations. A replacement with no timing overlap can appear as a removal and an addition. A large unanchored change above 250,000 candidate pairs is reported as one review range rather than guessed. Review ranges are excluded from the individual cue totals. Always check the dialogue and final sync.

## 한국어

독립 시험판입니다. 파일 페이지의 **Download raw file**로 설치 파일을 받고 SHA-256을 확인하세요. 기존 Caption Check와 별도로 설치됩니다. Premiere Pro 2026의 **창 → UXP 플러그인**에서 Caption Diff 26 Preview를 열고 **원본**, **수정** 순으로 SRT를 선택합니다. 양수는 뒤로 이동한 밀리초입니다. 예제는 2번 자막의 시작이 200ms, 종료가 700ms 늦어집니다. 반복 대사, 분할·병합과 문구 변경은 오인식할 수 있어 직접 대조하세요. 큰 변경은 검토 구간으로 표시하고 개별 집계에서 제외합니다. 이 도구는 타임라인이나 자막 파일을 수정하지 않습니다.

## Repeated dialogue in the CLI

The local command now matches repeated words such as “Yes” by checking the text **and both timestamps**. A combination must occur only once on each side, and the matches must remain in order. This helps locate a missing cue inside a long run of identical replies.

For an export with a shifted time origin, the command looks for a consistent offset. At least three distinct lines that occur once in each file must agree on the same start and end shift, with at least 80% support among all shared unique lines. The report still shows the actual millisecond changes. The command does not retime either file.

Repeated patterns can be ambiguous when timestamps coincide or an entire repeated passage moves by one cue. Check the audio before acting on any match. Large unresolved windows still request review. The experimental Lab build shares these CLI checks. The installed 0.1.1 preview keeps its original matching behavior.

명령줄 도구는 같은 대사가 여러 차례 나올 때 문구·시작·종료 시각을 함께 대조합니다. 전체 시간 이동을 추정해도 보고서에는 실제 이동량을 남깁니다. 반복 구간에서 여러 해석이 가능하면 음성과 대조하세요. 기존 패널 0.1.1의 동작은 유지됩니다.

### When the CLI requests review

If several cues have identical wording and identical start and end times, a missing copy can be impossible to identify. When the number of matching copies differs within an ordered window and both sides still contain the cue, the CLI marks that window as `review`. The range uses inclusive, one-based positions in each file. Exit code 3 means you should inspect these ranges. It does not mean that the original file was modified.

After establishing a global shift, the CLI can still pair rewritten lines around an insertion or deletion. Within an ordered, non-overlapping window, at least one endpoint must match the shift exactly. The other may differ by at most 250 ms or one quarter of the shorter cue, whichever is smaller. A competing overlap disables this shortcut for that window. The ordinary matcher then runs. This is a timing estimate, so check the audio.

For example, a line originally at 6–7 seconds is rewritten at 36–36.8 seconds after a 30-second shift. The detailed report shows `both` with `startMs: 30000` and `endMs: 29800`. Reversing the files reverses the signs.

명령줄에서 문구와 시작·종료 시각이 모두 같은 자막의 사본 수가 달라져 어느 사본인지 판별하기 어려우면 해당 구간을 검토 대상으로 표시합니다. 전체 시간 이동을 확인한 뒤 한쪽 경계가 정확히 맞고 다른 쪽 차이가 250ms와 짧은 자막 길이의 25% 중 작은 값 이내이면 문구가 바뀐 자막도 대응할 수 있습니다. 겹치는 후보가 있으면 이 추정을 적용하지 않습니다. 검토 구간은 파일 순번 기준이며 양 끝을 포함합니다.

<a id="lab26"></a>

## Caption Diff 26 Lab · 0.2.0

[Download experimental CCX](../packages/lab26/Caption-Diff-26-Lab-0.2.0.ccx) · [SHA-256](../packages/lab26/SHA256SUMS)

Choose **Download raw file**, verify the checksum, then open the CCX with Creative Cloud Desktop. Select **Window → UXP Plugins → Caption Diff 26 Lab**. For this exact build use the packaged CCX. The development builder uses the verified 0.2.0 matching modules independently of CLI changes.

Run `python3 scripts/lab26.py build-lab` from the repository root. This experimental build targets Premiere Pro 2026. Its separate ID `com.editnerdman.captiondiff26lab` leaves Preview 0.1.1 and Caption Check 1.2.0 intact. It uses a local file picker and has no network permission. The automated test exercises the unpacked panel with a simulated picker. On macOS 26.3 with Premiere Pro 26.0.2 we opened the two fictional files below through the native picker, switched from Korean to English and checked all three pages using Tab and Return. Preview remained installed. This check covers exported files only. Windows, other versions and production workloads remain untested.

Choose Demo or open [original](../examples/shift-original.srt) then [revision](../examples/shift-revision.srt). Expect 6 → 7 cues, five timing changes, one combined edit and one addition. Page 2 should show #4 shifted by +30000 / +29800 ms, the new #5 and the repeated reply moving from #5 to #6. Reverse the files to check removal and negative offsets.

실험용 패널은 기존 설치본과 별도 ID를 씁니다. 예시를 누르거나 위 원본과 수정본을 순서대로 선택하세요. 두 번째 페이지에서 4번의 문구와 시간 변경, 5번 추가, 기존 5번이 6번으로 이동한 결과를 확인하세요. macOS 26.3의 Premiere Pro 26.0.2에서 실제 파일 선택창으로 두 예제를 열고 한영 전환과 세 페이지의 결과를 확인했습니다. 시퀀스는 수정하지 않습니다. Windows와 다른 버전 및 방송 본편은 검증하지 않았습니다.

### File selection recovery · development build 0.2.1

The source builder includes the 0.2.1 recovery changes in 0.2.2. This build has simulated picker tests only. The downloadable 0.2.0 above is the build tested in Premiere. Both use the same Lab ID, so installing a development build can replace the installed Lab.

- Cancel either picker to keep the current page and comparison.
- If a revision fails, the panel hides the old report and keeps the original. Choose **Revision** again. If the original fails, start again with **Original**.
- The message identifies which input failed and distinguishes an unreadable file, empty input, size limits and invalid format or timing. Switching languages keeps the warning visible. **Clear** resets both inputs.

개발 빌드 0.2.1은 파일 선택창을 모의 시험했습니다. 위에서 내려받는 0.2.0과 ID가 같아 개발 빌드를 설치하면 기존 Lab이 교체될 수 있습니다. 선택 취소 시 현재 페이지가 유지됩니다. 수정본 오류 시 원본은 유지되므로 수정본만 다시 선택하세요. 원본 오류 시 원본부터 다시 선택하세요. 언어를 바꿔도 오류 안내는 유지되며 비우기를 누르면 처음부터 시작합니다.

### Review only · development build 0.2.2

When a comparison contains uncertain ranges, select **Review only** to page through those ranges. The summary still counts the entire comparison. Each row gives inclusive cue positions in the original and revision. Listen to the audio before deciding which copy changed. **All changes** restores the page you left. The control is disabled when no ranges need review.

**검토 구간만**을 누르면 대응 관계가 불확실한 구간만 모아 볼 수 있습니다. 위쪽 집계는 전체 비교 기준입니다. 각 행에는 원본과 수정본의 자막 순번이 표시되며 양 끝 순번도 포함됩니다. **전체 변경**을 누르면 기존 페이지로 돌아갑니다.

Automated tests use a simulated picker with four ambiguous ranges across two filtered pages. This source build has not been tested in Premiere. The downloadable Lab remains 0.2.0.

## Split and merge detection · CLI and browser

```sh
node scripts/caption-diff.cjs --groups examples/groups-original.srt examples/groups-revision.srt
```

Compare the [original](../examples/groups-original.srt) and [revision](../examples/groups-revision.srt). The first cue splits into #1–2, #2 stays the same at #3, and #3–4 merge into #4. Add `--summary` for totals. Without `--groups` the original JSON format is preserved.

Each split or merge counts as one operation. Positions are one-based and inclusive through `beforeEnd` and `afterEnd`. Millisecond deltas describe the outside edges of the group. The matcher checks one cue against multiple consecutive cues within a shared time span. It joins parts with spaces and normalizes whitespace and Unicode NFC. Punctuation and word boundaries must agree. Timing must be contiguous and match the original span after any established export offset. Matching words with gaps, overlaps or conflicting outer edges request manual review (exit 3). Adjacent groups can be detected without an unchanged cue between them if the timelines are ordered and non-overlapping. For example, remove the Ready cue from both sample files. The result is still one split and one merge. Without shared time boundaries, adjacent edits can still fall back to ordinary comparisons.

명령줄에서 `--groups`를 추가하면 자막 한 개를 여러 개로 나눈 경우와 그 반대를 각각 한 건으로 집계합니다. 예제 결과는 분할 1건, 병합 1건, 유지 1건입니다. 문구가 같아도 시간 공백이나 겹침, 양 끝 시각의 차이가 있으면 검토 대상으로 표시합니다. 두 파일의 자막이 시간순이고 서로 겹치지 않으면 연속된 분할과 병합도 공통 시각을 기준으로 구분합니다. 예제 양쪽에서 Ready 자막을 빼도 분할과 병합이 한 건씩 집계됩니다. 경계가 일치하지 않는 연속 편집은 일반 비교로 처리될 수 있습니다. 현재 배포한 패널에는 이 옵션이 없습니다.

## Review queue · 검토할 구간만 보기

```sh
node scripts/caption-diff.cjs --review-only examples/groups-original.srt examples/groups-gap.srt
```

The [gap example](../examples/groups-gap.srt) leaves 120 ms between the two parts of the first cue. Expect exit 3, one review range and one merge. The detail list shows only the review range. Check whether the pause was deliberate before adjusting either cue.

`--review-only` enables grouping and filters only the detail list. Both `--groups` and `--review-only` include one reason per review range and a `reviewReasons` tally. Add `--summary` to omit details. Counts always cover both complete files.

| Reason | What to check | 확인할 내용 |
| --- | --- | --- |
| `internal_gap` | Listen for a pause between parts. | 분할된 자막 사이의 공백이 의도된 것인지 확인하세요. |
| `outer_timing` | Compare the first start and last end after any export shift. | 전체 시간 이동을 감안해 처음과 끝 시각을 대조하세요. |
| `timeline_order_or_overlap` | Check for overlaps touching the range and out-of-order starts in either file. | 구간에 걸친 겹침과 두 파일의 시작 시각 순서를 확인하세요. |
| `duplicate_timing` | Compare identical copies at the same time against the audio. | 같은 시각에 반복된 대사를 원음과 대조하세요. |
| `alignment_limit` | Compare a smaller section around a known match. | 기준 대사 주변을 더 짧은 구간으로 나눠 비교하세요. |

예제에서는 첫 자막 사이에 120ms 공백이 있어 검토 1건과 병합 1건이 집계됩니다. 종료 코드 3은 검토할 구간이 있다는 뜻입니다. 상세 목록은 검토 대상만 보여주며 원문과 파일 경로는 출력하지 않습니다.

## Same words, different cue boundaries · 자막 재분할

```sh
node scripts/caption-diff.cjs --groups examples/resegment-original.srt examples/resegment-revision.srt
```

In the [original](../examples/resegment-original.srt), “the” ends cue 1. In the [revision](../examples/resegment-revision.srt), it starts cue 2. Grouped comparison reports one `resegment` operation for the two cues. Default comparison still reports two text edits.

After individual splits and merges, the remaining range must contain at least two cues on each side. The complete wording must match after whitespace and NFC normalization, and the wording must be divided differently. Ordered timelines with continuous, non-overlapping coverage in the candidate range and matching outer times after any verified shift qualify. Gaps or inconsistent outer times request review. A range can cover several changed boundaries. Check the individual lines for reading rhythm.

같은 문장의 단어가 옆 자막으로 이동한 경우입니다. 예제에서는 첫 자막의 마지막 단어가 두 번째 자막으로 넘어가므로 재분할 1건으로 집계됩니다. 양쪽 모두 자막이 두 개 이상이어야 하며, 전체 문구와 시간 범위가 같고 중간이 비지 않아야 합니다. 문구 배치가 그대로이고 시간만 달라진 경우는 재분할에서 제외합니다.

## Locate changes in the footage · 검토할 시각 찾기

```sh
node scripts/caption-diff.cjs --review-only --times examples/groups-original.srt examples/groups-gap.srt
```

Use `--times` to show the original and revised SRT positions for each change. In this example, look at **00:00:01,000 → 00:00:01,120** in the revision. The 120 ms gap follows cue 1. For an `internal_gap` review, each affected side lists all gaps with the preceding one-based cue position and duration in milliseconds.

`beforeTime` and `afterTime` use the earliest start and latest end in each range. An absent side is `null`. These are elapsed SRT timestamps. For a sequence with a different time origin, account for that offset before seeking. Signed changes remain in `startMs` and `endMs`. Omit `--review-only` to see every change. Summary output skips timestamps.

예제에서 수정본 1번 자막이 끝나는 1초부터 1.120초까지 120ms가 비어 있습니다. `--times`를 붙이면 원본과 수정본의 구간별 시작·종료 시각을 확인할 수 있습니다. 구간 안에 공백이 여러 개면 각각의 위치와 길이를 표시합니다. SRT 파일 기준 시각이므로 프리미어 시퀀스의 시작 시각이 다르면 그 차이를 반영하세요.

### Overlaps outside the edit · 다른 구간의 겹침

With cue starts in order, a split at 0–2 seconds can still be recognized when unchanged captions at 5–7 and 6–8 seconds overlap. A cue that extends into the proposed split still blocks automatic grouping, even if several shorter captions follow its start. End and start times that meet exactly are allowed. Out-of-order starts anywhere in either file disable automatic grouping.

두 파일의 시작 시각이 순서대로 배열되어 있다면, 뒤쪽 5~7초와 6~8초 자막이 겹쳐도 앞쪽 0~2초의 분할은 인식할 수 있습니다. 앞에서 시작한 긴 자막이 분할 구간에 걸치면 검토가 필요합니다. 자막이 끝나는 시각과 다음 자막이 시작하는 시각이 같으면 겹침으로 보지 않습니다.

### Find the conflicting cues · 겹치는 자막 찾기

```sh
node scripts/caption-diff.cjs --review-only --times examples/groups-original.srt examples/groups-overlap.srt
```

In the [revision](../examples/groups-overlap.srt), cues 1 and 2 overlap from **00:00:00,880 to 00:00:01,000**. The report gives the 120 ms intersection in `afterConflict`. The original has no conflict, so `beforeConflict` is absent.

For a timeline review, each affected side identifies one conflicting pair by one-based file positions. An `overlap` can involve a cue outside the range. For unordered files, `order` points to the first pair of reversed starts in that file. Check that pair first and compare again after any corrections.

수정본의 1번과 2번이 0.880초부터 1초까지 120ms 겹칩니다. `afterConflict`에서 두 자막의 순번과 겹친 시간을 확인하세요. 각 파일에서 원인이 되는 한 쌍씩 표시합니다. 시작 순서가 뒤바뀐 파일에서는 처음 역전된 두 자막의 순번과 시작 시각을 먼저 보여줍니다.

### Identical copies · 같은 시간의 중복 자막

```sh
node scripts/caption-diff.cjs --review-only --times examples/groups-duplicate.srt examples/groups-original.srt
```

The [first file](../examples/groups-duplicate.srt) contains two copies at 00:00:02,000–00:00:03,000 (positions 2 and 3). The other file contains one (position 2). Both copies are equally plausible, so the report leaves the identity of the removed copy unresolved.

For each `duplicate_timing` review, `duplicates` lists each set of matching captions with unequal copy counts across the two files. Each side shows its positions, count and actual SRT times, even when the exports have different time origins. The text stays out of the report. Several sets can share a single review range.

첫 파일의 2번과 3번은 시각과 문구가 같습니다. 두 번째 파일에는 2번 하나만 남습니다. 어느 쪽이 삭제됐는지 단정하지 않고 양쪽의 순번, 개수, 실제 시각을 표시합니다. 같은 검토 구간에서 여러 묶음의 개수가 달라지면 각 묶음을 따로 확인할 수 있습니다.

### Check a trim after an export shift · 전체 이동과 개별 길이 변경 구분

```sh
node scripts/caption-diff.cjs --review-only --times examples/shift-original.srt examples/shift-edges.srt
```

The [revision](../examples/shift-edges.srt) moves the program by 30 seconds. Compare original cue 4 with revised cues 4–5. The first word starts 100 ms later than expected and the last word ends 200 ms earlier. Listen around **00:00:36,100–00:00:36,800** to check whether the shorter display was intentional.

| Field in `edges` | Example (ms) | Meaning |
| --- | ---: | --- |
| `startMs`, `endMs` | +30100, +29800 | Observed changes from original to revision |
| `offsetMs` | +30000 | Estimated export shift, zero when no shift is applied |
| `residualStartMs`, `residualEndMs` | +100, −200 | Observed changes minus the export shift |
| `durationChangeMs` | −300 | Change in the full span, including any gaps |

With `--times`, an `outer_timing` review includes these fields and any internal gaps on each side. The review counts once even if both edges and a gap changed. No retiming is applied to the files.

예제에서는 전체가 30초 뒤로 이동했습니다. 그 차이를 빼면 수정본 4~5번은 원본 4번보다 100ms 늦게 시작하고 200ms 일찍 끝납니다. 전체 구간은 300ms 짧아졌습니다. 중간 공백도 있으면 위치와 길이를 함께 표시하며 검토 건수는 한 건으로 집계합니다.

## Local browser worker · 브라우저용 비교 모듈

Run `node scripts/build-worker.cjs > caption-diff-worker.js` from the repository root with Node.js 24. This produces a standalone classic Web Worker script for local comparison. The builder includes the same matcher and report formatter as the CLI. It does not package a Premiere panel. See [usage and ownership](../NOTICE.md).

Send a message with `before` and `after` as decoded UTF-8 SRT strings, `language` as `ko` or `en` and `view` as `all` (default), `review` or `summary`. Each input is limited to 2,000,000 UTF-8 bytes and 10,000 cues. Check file sizes and decode strictly before sending the strings.

Send `timeline: true` in a detailed view to receive `timeline` in report order. Each item has a zero-based stage, type and nullable before/after spans containing SRT start, end and reported gaps as [start, end, durationMs].

For three versions, add the SRT string `intermediate` and use `after` for the final version. Successful replies include `ok: true`, report `text` and a `stages` array of two count objects, in chronological order. Check each stage’s `review` separately.

A successful two-file reply contains `ok: true`, whole-file `counts` and plain report `text`. A positive `counts.review` means manual review is needed. Invalid requests return only `ok: false`. Render with `textContent` and terminate the worker after processing or when the selection changes. The worker does not read files, fetch resources or persist the captions.

브라우저용 비교 모듈은 원본과 수정본을 기기에서 비교하고 한영 보고서를 반환합니다. 파일당 UTF-8 기준 2MB와 자막 1만 개까지 처리합니다. 검토할 구간이 있어도 비교는 성공할 수 있습니다. 오류가 발생하면 원문과 오류 세부 내용을 반환하지 않습니다.


From a checkout of this repository, run `node scripts/check-site.cjs ../caption-tools` with a local copy of the public site. The check reads both language pages, compares the worker with the local build and validates the report entry points without contacting the network.

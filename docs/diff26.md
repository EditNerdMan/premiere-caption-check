# Caption Diff 26 Preview · 자막 변경점 비교

**0.1.1 · Independent preview for Premiere Pro 2026**  
[Download CCX](../packages/preview26/Caption-Diff-26-Preview-0.1.1.ccx) · [SHA-256](../packages/preview26/SHA256SUMS) · [Original](../examples/before-en.srt) · [Revision](../examples/after-en.srt)

Choose **Download raw file** on the CCX page. Verify the checksum and review the third-party installation prompt in Creative Cloud Desktop. This preview uses a separate plug-in ID. Keep the stable Caption Check panel installed. No network access is requested. If plug-ins are restricted, use the local command below.

In **Window → UXP Plugins**, open **Caption Diff 26 Preview**. Choose **Original**, then **Revision**. Switch to English or use Tab and Return. **Demo** replaces the current selection with fictional captions. **Clear** drops the input and report from the panel. Up to three changes appear per page.

The included English pair has three cues. Cue 2 starts 200 ms later and ends 700 ms later. Two other cues are unchanged. Positive values mean later. Numbers indicate file order, not SRT IDs.

## What was checked

On macOS with Premiere Pro 26.0.2, the preview installed alongside Caption Check. Both sample files were opened using the real UXP picker. Korean and English views displayed the same cue number and offsets. Windows, other host versions and production workloads are unverified. This preview reads exported SRT files. It cannot change a sequence or write back to an SRT.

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

Repeated patterns can be ambiguous when timestamps coincide or an entire repeated passage moves by one cue. Check the audio before acting on any match. Large unresolved windows still request review. These extra checks apply to the CLI only. The installed 0.1.1 preview keeps its original matching behavior.

명령줄 도구는 같은 대사가 여러 차례 나올 때 문구·시작·종료 시각을 함께 대조합니다. 전체 시간 이동을 추정해도 보고서에는 실제 이동량을 남깁니다. 반복 구간에서 여러 해석이 가능하면 음성과 대조하세요. 기존 패널 0.1.1의 동작은 유지됩니다.

### When the CLI requests review

If several cues have identical wording and identical start and end times, a missing copy can be impossible to identify. When the number of matching copies differs within an ordered window and both sides still contain the cue, the CLI marks that window as `review`. The range uses inclusive, one-based positions in each file. Exit code 3 means you should inspect these ranges. It does not mean that the original file was modified.

After a reliable global shift, consecutive rewritten lines can count as `both` when the window sizes match, starts are strictly increasing and both boundaries match the shift exactly. This is a timing-based estimate. Check the audio if dialogue was replaced or reordered.

명령줄에서 문구와 시작·종료 시각이 모두 같은 자막의 사본 수가 달라져 어느 사본인지 판별하기 어려우면 해당 구간을 검토 대상으로 표시합니다. 전체 시간 이동량과 각 자막의 양쪽 경계가 정확히 맞으면 문구와 시간이 함께 바뀐 것으로 추정합니다. 검토 구간은 파일 순번 기준이며 양 끝을 포함합니다.

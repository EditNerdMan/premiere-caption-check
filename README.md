# EditNerdMan Caption Check for Adobe Premiere Pro

[Director Studio 8 RC · Guide effects and approval workflow / 효과음 검수·선택 출력](director/DIRECTOR8.md)

[Director Studio 7 Beta 1 · Install and evaluate / 평가판 설치 안내](director/DIRECTOR7.md)

[Director Studio 6 RC1 · Evaluation / 방송 구성안·자료 대조·음량 검수](director/DIRECTOR6.md)

[Director Studio 5 · Rough cut to script, mix and Premiere 27](director/DIRECTOR5.md)

[Director Studio 4 · macOS desktop preview](director/DIRECTOR4.md)

[Director Studio 3 · Glossary review, PDF guides, sound timing and editable graphics trials](director/DIRECTOR3.md)

[Director Studio 2.0 · Learn editing cues, protect subjects and review flags in Premiere Pro 2026](director/DIRECTOR2.md)

[Director 1.1 · Learn caption design and sound timing from paired edits](director/LEARNING.md)

[Director Studio 1.0 · Korean speech to captions, transparent titles and effects](director/STUDIO.md)

[Premiere Pro 26.x · Caption Studio 26 v0.9 · Local AI review for Korean fillers and meaning-change alerts](docs/studio26.md)

[Broadcast Director · Analyze caption styles and sound cues on Mac](director/README.md)

**[Check an SRT in your browser](https://editnerdman.github.io/caption-tools/check-en.html)** · **[Compare two SRTs](https://editnerdman.github.io/caption-tools/check-en.html#diff)** · **[Download Caption Check for Premiere 27.0+](https://github.com/EditNerdMan/premiere-caption-check/releases/latest)**

**Can you spot the 120 ms gap?** [Try the fictional sample](https://editnerdman.github.io/caption-tools/check-en.html?sample=gap#diff) · [Join the public test for 10 editors on GitHub](https://github.com/EditNerdMan/premiere-caption-check/issues/2). No installation or upload. Keep real captions and screenshots private.

[한국어 가이드](docs/ko.md) · [Install guide](https://editnerdman.github.io/caption-tools/guide.html#en)

**Free for personal and paid editing work** · [Usage terms](NOTICE.md) · [GitHub Releases](https://github.com/EditNerdMan/premiere-caption-check/releases)

Catch an overlap before delivery. Open a UTF-8 SRT, inspect flagged cues, then compare a revised export without changing the Premiere project or either file.

![Timing illustration. Before, two cues overlap by 200 ms and cue 2 runs at 22 characters per second. After, zero overlap and 11 characters per second.](docs/demo.gif)

*Illustration of the bundled sample results. The panel reports text, not a graphical timeline. An editor made the timing changes.*

## Compare two exports with Caption Diff

[Try three versions](https://editnerdman.github.io/caption-tools/check-en.html?sample=stages#diff) to see a 120 ms gap appear in the first edit and disappear in the second.

[Try the browser example](https://editnerdman.github.io/caption-tools/check-en.html#diff) · [한국어로 변경점 분석](https://editnerdman.github.io/caption-tools/check.html#diff)

Choose **Try a sample**. The revision leaves a 120 ms gap between cues 1 and 2 and merges two later cues. Select **Show review ranges only** to isolate the gap. Choose **Summary without cue numbers or times** for counts and review reasons. **Save TXT** exports the displayed view. Dialogue and filenames stay out of the report.

[Open the gap sample](https://editnerdman.github.io/caption-tools/check-en.html?sample=gap#diff) and check whether the 120 ms gap stays visible with the review filter on. [Share your result in a public GitHub issue](https://github.com/EditNerdMan/premiere-caption-check/issues/new?template=caption-diff.md). Use fictional examples only. Leave out files, screenshots and reports.

| Workflow | Where to start |
| --- | --- |
| Inspect wording, timing, splits, merges and resegmentation | [Browser comparison](https://editnerdman.github.io/caption-tools/check-en.html#diff) or [local commands](docs/diff26.md). Use UTF-8 SRT exports. |
| Compare exported files inside Premiere 2026 | [Caption Diff 26 Lab 0.2.0](docs/diff26.md#lab26) or [Preview 0.1.1](docs/diff26.md). Both experimental builds were tested with samples on macOS and Premiere Pro 26.0.2. Grouped reports are available in the browser and CLI. |
| Check a single SRT for reading speed and overlaps | [Browser checker](https://editnerdman.github.io/caption-tools/check-en.html) or the stable Caption Check 1.2.0 panel for Premiere 27.0+. |

These comparisons use exported files and leave your timeline unchanged. Verify the suggested matches against the audio.

## Try the English timing challenge

[Watch the 27-second demo and try both versions](https://editnerdman.github.io/caption-tools/check-en.html#challenge) · [Watch on YouTube](https://youtube.com/shorts/GK4908gm_p4) · [Share a test result](https://github.com/EditNerdMan/premiere-caption-check/issues/new?template=field-test.md)

**Using Premiere 2026 or another editor?** Export an SRT and use the browser checker or the [local batch command](docs/batch.md). No plug-in is needed for either workflow.

```sh
node scripts/caption-check.cjs examples/before-en.srt examples/after-en.srt
```

Use Node.js 24 from the repository root. Exit 1 is expected for the flagged first file. Use `--summary --json` to omit filenames, timestamps and caption text.

## Try the Premiere panel in a minute

1. Download `EditNerdMan-Caption-Check-1.2.0.ccx` from the [latest release](https://github.com/EditNerdMan/premiere-caption-check/releases/latest). Compare its [SHA-256 checksum](packages/SHA256SUMS). Version 1.2.0 was installed and run in Premiere Pro 27.0.0 on macOS 26.3. Windows is untested. This independent build targets Premiere Pro **27.0+**.
2. Open the CCX in Creative Cloud Desktop. Review the third-party installation prompt. Open **Window → UXP Plugins → EditNerdMan Caption Check** in Premiere. See [installation and removal](docs/install.md).
3. Select **English**, set the limit to **12**, then choose **Compare example**. Expect **2 → 0 flagged cues**. To try the file picker, load [before.srt](examples/before.srt) with **Before** and [after.srt](examples/after.srt) with **After**.

| What changed? | Before | After |
| --- | ---: | ---: |
| Cue 2 | 2.800–3.300 s | 3.000–4.000 s |
| Overlap with cue 1 | 200 ms | 0 ms |
| Cue 2 reading speed | 22 char/s | 11 char/s |
| Cues flagged for any reason | 2 of 3 | 0 of 3 |

## What the report means

Six checks cover malformed timestamps, invalid duration, empty text, out-of-order starts, overlaps and reading speed. Two overlapping cues both get flagged. A cue can have multiple flags. Numbers refer to file order, starting at 1. The comparison shows counts for each file. Check changed wording, cue alignment, sync and delivery requirements separately.

The panel reads selected files locally. It has no network permission, telemetry, project edits or automatic fixes. The standalone [browser checker](https://editnerdman.github.io/caption-tools/check-en.html) is a separate way to inspect an SRT.

[Limits and test procedure](docs/install.md) · [Report a reproducible problem](https://github.com/EditNerdMan/premiere-caption-check/issues/new/choose) · [Version notes](CHANGELOG.md) · [Usage and rights](NOTICE.md)

**EditNerdMan** — [Broadcast editing and automation](https://editnerdman.github.io/caption-tools/)

[Caption fixes on YouTube: EditNerdMan](https://www.youtube.com/@EditNerdMan)

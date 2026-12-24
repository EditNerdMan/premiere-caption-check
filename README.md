# Sungjin Caption Check for Adobe Premiere Pro

[한국어 가이드](docs/ko.md) · [Try the browser checker](https://gotjr2.github.io/sungjin-studio-showcase/check.html) · [Get the CCX and install guide](https://gotjr2.github.io/sungjin-studio-showcase/guide.html#en)

**Free for personal and paid editing work** · [Usage terms](NOTICE.md) · [GitHub Releases](https://github.com/gotjr2/premiere-caption-check/releases)

Catch an overlap before delivery. Open a UTF-8 SRT, inspect flagged cues, then compare a revised export without changing the Premiere project or either file.

![Timing illustration. Before, two cues overlap by 200 ms and cue 2 runs at 22 characters per second. After, zero overlap and 11 characters per second.](docs/demo.gif)

*Illustration of the bundled sample results. The panel reports text, not a graphical timeline. An editor made the timing changes.*

## Try it in a minute

1. Download [Sungjin Caption Check 1.1.0](packages/Sungjin-Caption-Check-1.1.0.ccx) using **Download raw file**. Compare its [SHA-256 checksum](packages/SHA256SUMS). This independent build targets Premiere Pro **27.0+**.
2. Open the CCX in Creative Cloud Desktop. Review the third-party installation prompt. Open **Window → UXP Plugins → Sungjin Caption Check** in Premiere. See [installation and removal](docs/install.md).
3. Select **English**, set the limit to **12**, then choose **Compare example**. Expect **2 → 0 flagged cues**. To try the file picker, load [before.srt](examples/before.srt) with **Before** and [after.srt](examples/after.srt) with **After**.

| What changed? | Before | After |
| --- | ---: | ---: |
| Cue 2 | 2.800–3.300 s | 3.000–4.000 s |
| Overlap with cue 1 | 200 ms | 0 ms |
| Cue 2 reading speed | 22 char/s | 11 char/s |
| Cues flagged for any reason | 2 of 3 | 0 of 3 |

## What the report means

Six checks cover malformed timestamps, invalid duration, empty text, out-of-order starts, overlaps and reading speed. Two overlapping cues both get flagged. A cue can have multiple flags. Numbers refer to file order, starting at 1. The comparison shows counts for each file. Check changed wording, cue alignment, sync and delivery requirements separately.

The panel reads selected files locally. It has no network permission, telemetry, project edits or automatic fixes. The standalone [browser checker](https://gotjr2.github.io/sungjin-studio-showcase/check.html) is a separate way to inspect an SRT.

[Limits and test procedure](docs/install.md) · [Report a reproducible problem](https://github.com/gotjr2/premiere-caption-check/issues/new/choose) · [Version notes](CHANGELOG.md) · [Usage and rights](NOTICE.md)

**김성진 · Sungjin Kim** — [Broadcast editing and automation](https://gotjr2.github.io/sungjin-studio-showcase/)

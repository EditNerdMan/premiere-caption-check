# EditNerdMan Caption Check for Adobe Premiere Pro

**[Check an SRT in your browser](https://editnerdman.github.io/caption-tools/check-en.html)** · **[Download the Premiere panel](https://github.com/EditNerdMan/premiere-caption-check/releases/latest)**

[한국어 가이드](docs/ko.md) · [Install guide](https://editnerdman.github.io/caption-tools/guide.html#en)

**Free for personal and paid editing work** · [Usage terms](NOTICE.md) · [GitHub Releases](https://github.com/EditNerdMan/premiere-caption-check/releases)

Catch an overlap before delivery. Open a UTF-8 SRT, inspect flagged cues, then compare a revised export without changing the Premiere project or either file.

![Timing illustration. Before, two cues overlap by 200 ms and cue 2 runs at 22 characters per second. After, zero overlap and 11 characters per second.](docs/demo.gif)

*Illustration of the bundled sample results. The panel reports text, not a graphical timeline. An editor made the timing changes.*

## Caption Diff for Premiere 2026 · Preview

[Download the separate preview and try the sample pair](docs/diff26.md) · [자막 변경점 비교 안내](docs/diff26.md#한국어)

See which cues moved or changed wording between two SRT exports. Tested in Premiere Pro 26.0.2 on macOS. The stable Caption Check 1.2.0 panel still requires 27.0+.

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

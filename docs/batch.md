# Check several SRT files locally

Export UTF-8 SRT files from your editor. This standalone command runs in Node.js 24 and uses the same inspection code as Caption Check. It needs no packages, login or Premiere session. The 1.2.0 Premiere panel itself requires 27.0 or newer.

From the repository root, run the following command.

```sh
node scripts/caption-check.cjs --limit 12 examples/before-en.srt examples/after-en.srt
```

Expect **2 of 3** cues flagged in the first file and **0 of 3** in the second. Cue 2 starts 200 ms early and shows 11 characters in half a second. In the revision it starts at 3 seconds and ends at 4 seconds. Check your dialogue before making a similar edit. The tool counts findings independently for each file and leaves the text and timing untouched.

For automation, add `--json`. Output includes input paths, cue numbers, millisecond timestamps when valid, speeds and flags. It omits caption text. Keep reports local or remove identifying paths before sharing. Supply explicit paths and quote spaces. Use `./` before a filename that starts with a dash.

| Exit | Meaning |
| --- | --- |
| 0 | All files passed the selected checks |
| 1 | One or more cues need review |
| 2 | Invalid options or at least one file could not be inspected |

A file error takes priority over flags. Remaining files are still inspected. The limit is an integer from 1 to 80. Each input must contain 1–10,000 blocks within 2,000,000 UTF-16 code units. Use plain timestamps and blank lines between cues. See [limitations](install.md).

[Report your sample results](https://github.com/EditNerdMan/premiere-caption-check/issues/new?template=field-test.md)

## Share counts without exposing filenames

```sh
node scripts/caption-check.cjs --summary --json examples/before-en.srt examples/after-en.srt
```

Summary mode replaces paths with input numbers, including unreadable files. It omits cue-level data and counts each flag separately. For the first sample, two cues overlap and one of those also exceeds the speed limit. That means two flagged cues, even though the flag counts add up to three. Review the output before sharing it. Use fictional examples for public issues.

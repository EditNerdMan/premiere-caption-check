# Installation & verification

**1.2.0 · Independent CCX build · Premiere Pro 27.0 or newer in the manifest.** This minimum is a target. Compatibility with every OS and host build has not been verified. This is an independent project by EditNerdMan.

## Check the download

In the folder containing the downloaded CCX, run one of the following and compare the entire digest with [SHA256SUMS](../packages/SHA256SUMS).

- macOS — `shasum -a 256 EditNerdMan-Caption-Check-1.2.0.ccx`
- Windows PowerShell — `Get-FileHash .\EditNerdMan-Caption-Check-1.2.0.ccx -Algorithm SHA256`

If the digest differs, stop. Check that you downloaded the CCX from the [latest release](https://github.com/EditNerdMan/premiere-caption-check/releases/latest) rather than an HTML page or the source archive. A matching digest identifies the file. It does not certify the publisher.

## Install and remove

Open the CCX in Creative Cloud Desktop. Review its independent distribution warning and the request to choose files. Once installed, open **Window → UXP Plugins → EditNerdMan Caption Check**. If the panel is absent, verify the host version and Creative Cloud’s Manage Plugins listing. Restart Premiere after saving your work. If installation is blocked, use the [web checker](https://editnerdman.github.io/caption-tools/check.html) or ask your administrator.

To disable or uninstall, open Creative Cloud Desktop → Manage Plugins → EditNerdMan Caption Check → … and choose the corresponding action. See [Adobe’s installation guide](https://developer.adobe.com/premiere/uxp/plugins/distribution/install/).

## Verification scope

Version 1.2.0 changes the displayed name and version only. The checking scripts are identical to 1.1.0. On 2026-12-26 the 1.2.0 CCX was installed on macOS 26.3 with Premiere Pro 27.0.0, after removing 1.1.0. The installed manifest, page and scripts matched this repository. In the running panel, `before.srt` and `after.srt` were chosen through the file picker. Flagged cues went from 2 to 0. Cancelling the picker kept the previous result, the English and Korean labels switched, and both SRT files were unchanged.

The installation used Adobe's command-line plugin installer. The Creative Cloud Desktop prompts, a Mac that never had an earlier version, other Premiere versions and Windows remain unverified.

## Troubleshooting

- Select the original first. Choosing a new original resets the comparison. Cancelling a picker keeps the previous result.
- Use blank lines between cues and plain timestamps such as `00:00:01,000 --> 00:00:03,000`. Use UTF-8. Invalid sequences, a literal replacement character or a null character can trigger a file warning.
- Up to 10,000 blocks and 2,000,000 UTF-16 code units per file. Files are read into memory before inspection. Up to 100 flagged cues per file appear in detail.
- Reading speed uses normalized Unicode code points per second after removing tags and collapsing whitespace. Remaining spaces and punctuation count. The integer limit is 1–80. Unrounded speed drives flags. Some displayed values round to the threshold.
- Unsupported timing extensions can produce format flags. Review artistic overlaps by hand. Counts alone cannot establish delivery readiness.

## Reproduce the checks

Run `node --test tests/check.test.js` with Node 24 and `python3 scripts/check.py` with Python 3.9+ from the repository root. File picker tests use a mock UXP interface. Manual checks in Premiere remain separate.

[한국어](ko.md) · [Back to the project](../README.md)

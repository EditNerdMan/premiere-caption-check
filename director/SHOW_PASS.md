# Series review · 프로그램별 연출 검수

This local macOS workflow adds review suggestions to an existing Director Studio rough-cut package. Keep the package together and work on copies. It needs a zero-start 1920 × 1080 picture at 30000/1001 fps, original 48 kHz PCM16 program audio, words.json, cuts.json and vision.json. Use new destinations for each plan and output. Keep motion files, transcripts and plans private.

## Create a plan

Run from the installed directory with the Swift toolchain available.

```sh
swiftc gestures.swift -o gestures
./gestures "/path/Rough/picture.mp4" "/path/Rough/motion.json"
.venv/bin/python -B show_pass.py "/path/Rough" "/path/Series.json" "/path/Plan.json"
```

The first draft sets a theme from distinct Korean topic cues. Ties and sparse evidence use a neutral style. Reuse the same Series.json for subsequent episodes in that programme. Use separate locks for unrelated shows. This is a selection from built-in styles. It does not reproduce a programme's proprietary design.

The local gesture scan records normalized face and pose measurements. A hand cue or mouth shape does not establish emotion or intent. Check the script against the frame, original dialogue, cut boundaries and existing titles. Review the notes field for source evidence. There may be no suitable events. In that case supply reviewed lines using the schema in [EDIT_PASS.md](EDIT_PASS.md), or leave the footage alone.

## Render a reviewed plan

```sh
.venv/bin/python -B show_pass.py "/path/Rough" "/path/Series.json" "/path/Review" --approved "/path/Plan.json"
```

The default protects existing mixes. For an isolated dialogue source only, add --dry-dialogue to both invocations. The decisions array lists suggested times and hold reasons. Only copy individually reviewed, eligible at values in seconds into approved_fx. Keep the decisions unchanged. Check the result against the original sound. Missing or uncertain words can cause errors. A timing hit is not a judgement of artistic quality.

Use Watch.mp4 and DirectorMix.xml for the levelled audition. Check audit.json and level.json before sharing. Check each actual source separately for sound permissions and delivery requirements. Never use a HOLD result for delivery.

## 한국어 안내

가편 분석 폴더를 복사하고 위 순서로 동작 분석과 대본 제안을 실행합니다. 같은 프로그램에서는 같은 Series.json을 지정합니다. 처음 선택한 스타일이 맞지 않으면 검토 후 다른 잠금 파일을 사용합니다. 서로 다른 프로그램에는 다른 파일을 사용하세요.

대본과 실제 화면을 확인한 뒤 script와 protect를 편집합니다. 얼굴 움직임은 표정 후보이며 출연자의 의도를 확정하지 않습니다. 기본값은 효과음 추가 중지입니다. 대사 분리본에서만 두 명령에 모두 --dry-dialogue를 지정하고, 청취를 마친 허용 후보의 시각만 approved_fx에 넣습니다. 자동 검수 통과 후에도 원음 청취와 편집 승인이 필요합니다.

## Desktop operator review

Open an analyzed 1080p, 30000/1001 zero-start package, then press **원클릭 연출** (Command-J). Without a loaded package, select its folder. Keep picture.mp4, program.wav (48 kHz stereo), words.json and vision.json together. Cut and gesture analysis runs if missing. Use a fresh folder for each source. Never reuse analysis from different footage.

The default protects mixed audio. In **연출**, enable the isolated dialogue option only for a verified dry track. Suggestions never insert sound here. Review sound.json for holds or audition suggestions. Use the existing approved sound workflow for placement. Choose a previous series-design.json for a recurring show. Automatic selection creates a new lock per run.

Review folders are local and may contain sensitive speech, media, paths and analysis. Keep them private and next to the source. Draft/Watch.mp4 and Draft/DirectorMix.xml contain unapproved suggestions. With no captions, the monitor plays the source and no XML is produced. Use **검토 이어가기** to restore votes. Click 채택 after editing text. Decisions save immediately. Rendering reads saved votes and rechecks source fingerprints. Only accepted and edited captions enter a new Approved folder. Check the audio, layout and source media before handoff.

Adoption counts accepted plus edited over accepted, edited and rejected. Pending rows are excluded. No reviews means no rate. Timing matches with isolated effect onsets are a proxy for placement, never an editorial vote. Candidate-level accuracy omits events outside the proposal set. Compare insertion recall and false positives alongside accuracy.

## Paired program references and listening cues

With the local Writer environment installed the review also ranks topics from transcript windows. Only terms found in recognized speech are eligible for the constrained prompts. The language model can still select an irrelevant topic. Check each cue against the shot. Use --no-writer to skip this stage. The existing package review works without the optional model. Run only with a trusted local model.

To learn a series template, align a clean and a finished clip from a training episode at corresponding picture times, compensating for edits and speed differences. Export equal arrays of 256 by 144 grayscale uint8 frames sampled every 0.25025 seconds as NumPy files. Check frame pairs manually. Run the following with the installed Python environment.

    python pair_cues.py clean.npy master.npy series-design.json learned.json

Select learned.json under the desktop series design control for future episodes. The measured central overlay density sets spacing and the lower-third estimate guides topic style. These measurements include graphics and motion residuals. They are not caption labels. Keep arrays, locks, transcripts and media local. Exclude evaluation episodes from training.

For verified isolated dialogue only, the extra listening queue ranks word boundaries with a regularized logistic model trained on four dialogue / isolated effects pairs. Each second-stage item stays silent, never enters approved_fx and shares no automatic placement path. The budget is about three additional checks per minute. The score ranks inspection points, not mixing decisions. On mixed sources this queue is disabled. Evaluate one-to-one matches against all isolated onsets, including misses outside the proposals, and report the added review load.

## Story memory and personal preferences

The desktop **연출** menu can learn from a selected, completed local review folder. Select **내 검토 폴더 학습** only for real editor decisions. Save edits in the review panel before training. Only use folders you trust. The tool checks the media fingerprint and cue identities. A new Personal JSON is written in that folder and selected for this session. Select it again under **프로그램 디자인·개인 설정 선택** after relaunch. Choose **개인 설정 해제** to stop using it. Keep separate profiles for separate programs.

The file keeps per-source digests, aggregate accept/edit/reject counts per cue type, accepted lengths and the series settings. It never copies caption text into the learned statistics. Pending votes do not count. Relearning a reviewed digest replaces its statistics. The current source is excluded from its own preference scoring. After four reviewed acceptances, typical lengths affect ranking. Frequently rejected types may be held for review in held_personal. Nothing in this process approves, inserts or publishes a suggestion.

Story decisions can pair an earlier question or expectation with a later response. Memory closes after a long pause or sensitive dialogue. A 45-second bound applies to setup recall. Inspect the recorded evidence and source media. This is transcript-based inference, not speaker identification. The optional extra sound queue uses a smaller review budget. Reduced load can mean more missed effects.

## Private Premiere project memory

Use a separate private folder outside the repository. Select one approved master sequence per episode. Exclude alternate cuts and all validation episodes before collecting observations.

```sh
python project_memory.py extract /private/a.prproj "Master A" /private/a.json
python project_memory.py extract /private/b.prproj "Master B" /private/b.json
python project_memory.py learn debate /private/profile.json /private/a.json /private/b.json
python operator_review.py draft /private/input /private/review --series /private/profile.json
```

The local profile includes actual text examples and filenames. Keep it and the review folder private. Pass the same profile as the parent when saving editorial preferences. Extraction reads supported compressed projects and skips muted tracks. Native text and font tokens are best effort. Unreadable graphics, nested sequences, rendered titles, fill, stroke and transforms need visual checks. Track numbers start at one. Placement times are sequence seconds. Source in-points and parameter key times are raw ticks. Volume parameters and clip gain are raw project values, unsuitable for direct dB or loudness reporting.

The learner groups titles by punctuation, length, likely role and available font. It counts one-to-one sound starts within 450 ms, retains unpaired observations in the asset catalog and collapses repeated identical text timelines. Proximity alone cannot establish intent. Use independent episodes to check both timing and exact asset choice. Distinguish known-font tests from text-only tests.

When there are draft captions, archive-review.json contains suggested typography, track and duration. Existing mixes suppress sound advice. On dry inputs, repeated associations can suggest a file and timing for audition only. Verify rights, timing, dialogue clearance and final levels before insertion. The selected theme stays locked. The operator does not automatically render an inferred font or insert an archived sound.

## Reference treatment and long-form review

The learn command also estimates phrase length, punctuation and commonly used fonts for short editorial graphics. For optional color sampling append `--rgb clean.npy master.npy` with synchronized RGB uint8 arrays shaped (frames, height, width, 3). Use a different episode for verification. The estimator requires at least six stable lower-third samples. It approximates bright lettering and a dark edge. Check the actual installed font and safe placement before delivery. Complex motion, multi-color callouts and layered speech graphics need manual review.

For mixed HD sources add `--timeline-preview` to the draft command. This writes a local Premiere XML, transparent title cards, a copy of the conformed video, measured stereo PCM and an audit log. It skips the video preview encode. Existing mixes stay free of extra effects. On dry material the archive shortlist separately checks speech, cuts, sensitive context and support. Held suggestions do not count as approvals.

For changed cuts use finishing_memory.match_scene on two 2 Hz grayscale proxies (46 by 80 pixels). It compares five frames and abstains on ambiguous or weak matches. Inspect the paired frames. A match only identifies a likely shot. Count wording, placement and sound matches separately.

## Linking scenes on the editor's machine

Build SceneRead on macOS with `swiftc -O SceneRead.swift -o SceneRead`. Run `./SceneRead movie.mp4 times.json newFolder` on approved training footage. Supply an array of sample times in seconds. This saves numbered local PNGs and observations.json. Match the source and the finished sequence independently of edit order. Keep original video, frames, OCR results and profiles private.

Use `python scene_memory.py series.json manifest.json learned.json`. Paths in the manifest are relative to it. Provide the following JSON files using the listed keys.

* `pairs` contains an array with rough seconds `at`, final seconds `master`, mean grayscale error `error` and next-best distance gap `margin`. Use five-frame comparisons from matching 2 Hz proxies. Sample at uniform intervals for rate estimates.
* `words` and `motion` refer to the studio transcript and gesture samples. `events` contains isolated effect onsets with seconds `at` and frequency class `band`. Never treat a full mix as a separate effects stem.
* `readings` and `originals` point to the respective final and rough observations. OCR subtraction reduces existing signage but cannot guarantee authorship. Inspect the matches.
* Optional `cards` entries pair a `titles` file of native graphic observations in sample order with an `images` directory produced by SceneRead. The renderer approximates a light caption strip. It does not reproduce speaker identities, logos, artwork or transitions.

Pass learned.json via `--series` when drafting a different episode. Reuse it as the parent when saving preferences. Scene associations gate short Korean suggestions and audition hints. The rules use lip and wrist geometry as cues, not proof of a person's inner state. Audio recommendations never add files automatically. Inspect existing source captions and all generated text before approval.


### Optional local writer and sound review

Run the existing draft command with `--no-writer --personal-writer /private/adapter --timeline-preview` to use a trusted MLX adapter with the installed base model. Keep inputs, output folders, original projects, templates and adapters private. No personal model is included. This is a CLI review path. It requires the installed MLX Python environment.

* For each approved graphic in a training episode, use scene_memory.scene at its observed time, local_writer.prompt for the prompt and the verified graphic text as completion. Split by episode before fitting. Use MLX LoRA with masked prompts. Check validation and screen output separately. Store the selected adapter config and weights alongside targets.json (training text array), sound.json (editor_memory.learn on prepared project rows grouped by sequence) and optionally cuts.json (learn_cuts from independent aligned pairs, stem onsets, cuts, words and motion).
* writer-output.json includes rejected generations. Free generations never enter the timeline. Only pattern-based alternatives ranked by adapter loss are eligible for draft placement after timing, visibility and overlap checks. Their wording is authored in code. Always check context before approving.
* sound-evidence.json gives the category, offset and raw project value when supported. cut-review.json lists optional listening points from an aligned stem. Reference peaks are measured dBFS, never gain commands. The observed fraction is descriptive. Neither list triggers playback.
* To build a per-show index use editor_memory.library with a mapping from sequence keys to (project path, extracted project data) and samples keyed by (sequence key, graphic ID). Check source_digest before using pointers. match_card checks text, time and ambiguity. A still cannot recover editable animation.


### Local scene archive, placement and review

Keep project snapshots, transcripts and all derived JSON outside the repository. Work on copies. Archive the entire Premiere project with scene_bank.restore(source, new_file, expected_sha256). This preserves native text and motion data. Linked media, third-party effects and installed fonts still need separate verification. The program index maps program names to scene_bank.locate records from editor_memory.library. A verified archived path can be recorded as project_copy.

```sh
python scene_bank.py restore index.json Show sequence-key 1234 review.prproj
python scene_bank.py fit training.json profiles --program Show
python operator_review.py draft input output --series series.json --no-writer --scene-bank profiles/bundle.json --timeline-preview
```

Use the installed Python environment. Each manifest input needs an episode key, a program and the path to a project_memory extraction. Optional rows and observations must correspond in order, one observation per sampled title. Words are timestamped ASR tokens. Split all versions of a test episode out before fitting.

```json
{"exclude":["held-out"],"inputs":[{"program":"Show","episode":"train-A","project":"timeline.json","rows":"titles.json","observations":"screen.json","words":"words.json"}]}
```

The local statistical model learns punctuation, length and ending preferences from candidate editorial graphics near prior dialogue. It ranks authored alternatives. Context links are hypotheses. OCR evidence in linked.json is separate. Never count all spoken subtitles as independently authored jokes. This workflow does not update the optional neural adapter.

Sound labels use nearby linked events. A missing event is a proxy for holding a cue, not confirmed intent. sound-audit.json evaluates by leaving out one source project at a time. The sound list is for listening only. No gain is inferred from proprietary raw volume. Review dialogue-review.srt against its confidence and reading-speed flags. Timeline previews omit graphics flagged for collisions. For time saved, use paired_time only with approved outputs for the same source and scope, measuring active labor including fixes. A negative result means more work.


Use `python scene_bank.py validate training.json validation.json approved.json` on two disjoint episode sets from one program. Supply linked rows with a program field. Only use the resulting templates for preview. Each role and length category needs ten or more held-out samples with at least 95% joint agreement on font and vertical center within 12 pixels at 1080p. These are conservative preview defaults. This check cannot certify animated effects, fonts installed on the editing machine or editorial quality.

## Private writer and original-source checks

Run `python writer_corpus.py reviewed.json private-split --hold-out episode-B` in the local runtime. Use a new output path. The input is an array of records containing episode, line, target, role (situation), approved (true) and optional signal (neutral, hand, smile or both). Assign a stable program and episode key before splitting. Review source labels and rights locally first. Normalized repeated targets are reserved for validation first. Only reviewed records qualify. Never substitute dialogue transcripts or multiply records to hit a quota.

Use the resulting JSONL files for local adapter training and evaluate on an untouched episode. For draft review, pass the private adapter directory with targets.json and sound.json to `--personal-writer`. The adapter scores constrained suggestions. Free text stays off the preview timeline. Gesture, expression and earlier dialogue are supporting evidence. They do not establish intent. Screen changes and repeated text can veto placement. The preview requires editorial review.

- `effect_match.scan` accepts mono reference and stem arrays at the same sample rate. Trim to the source in-point, restore the window offset, then use `link` per episode with matching asset identifiers. `learn` summarizes recurring observations. Gain is relative to the reference. Residual alignment error is not a creative delay. Playback remains off.
- `motion_archive.sequences` and `snapshot` preserve available numbered frames. Check expected head, tail and cadence against the edit. `archive` keeps a verified project copy and a component index. Linked media, fonts, plugins and native text editability require separate checks.
- Keep footage, scripts, project copies, models and manifests private. A matched audio window or a sampled still cannot establish caption acceptance, full animation fidelity or labor savings.

## Editorial review and native templates

The local personal writer can use role references, repeated speech, a pun or a callback with a shared topic in the previous 90 seconds. These are conditional suggestions. Roles are inferred from speech, not verified speaker identities. A single word crossing the context boundary cannot count as two utterances. Keep the first draft and its hash separate from subsequent editorial tuning.

Optional sound review uses `effect_match.cue_profile` on a mapping from episode IDs to (titles, waveform-confirmed hits). Each hit has an asset ID, onset in seconds and relative gain_db. Save the resulting private JSON as wave-profile.json inside the adapter directory. Inspect wave-review.json for holds. Missing waveform evidence is unknown. No new audio is mixed automatically. Evaluate decisions against explicit silent and insertion examples before enabling any playback workflow.

Use `template_source.preserve(path, new_folder)` locally for compatible MOGRTs. It stores the intact archive and single embedded Premiere or After Effects project under fixed filenames and verifies both byte streams. Retain the archive for dependencies. An isolated project may not open without them. No plugins, scripts or templates are executed. Font availability and matching renders must be checked separately. Do not redistribute source packages.

## Local template copies and restraint

Run `python graphic_copy.py manifest.json new-directory` against trusted local originals. Supply a JSON array such as `[{"path":"sample.mogrt","edits":{"도전":"반전"}}]`. Use exact individual text runs. Shorter and longer strings are supported for uniquely referenced native runs. Keep line break types and count unchanged, use printable BMP characters and limit each replacement to 256 characters. A valid edit may still overflow its original design. Only a unique length-delimited run in a supported Premiere graphic is eligible. Test each output in a separate sequence. Multiple styles can split a sentence across runs. A match can refer to hidden text. Check the exported frame and compare it again after reopening. This experimental writer does not adjust typography or reflow and does not resave the original. AE-authored entries stay in the handoff until the matching host is available. No third-party templates or project data are distributed.

To condition private training, add an optional intent label to each reviewed record. Supported labels are defined in local_writer.prompt. Keep inferred labels separate from confirmed author decisions. Add intent-enabled.json to a compatible adapter directory for rule-based inference. The local text model uses transcript and scene tags, not raw frame tensors. Check restraint.json for held jokes and quiet windows. Use explicit editor review for ambiguous speech, emotional or instructional scenes. Skip silent tracks before transcription. A missing true peak blocks the timeline preview to avoid using spurious cached words.

For transcript-aware styling use `cue_selection.choose(rows, words, cuts, profiles, rate, folder)`. Rows use frame numbers and transcript/cut times use seconds. Only profiles explicitly opting in via prefer_brief can substitute a high confidence, directly spoken Korean descriptor. Supply separate lead and emphasis source runs in the brief profile and a fallback reaction run. Inspect cues.json for timing, text, source and hold status. The tool prepares local assets only. Check visible text and title-safe placement after importing.

For approved short reactions, call `graphic_copy.route(rows, mapping, new_folder)` with frame-based audit rows and a mapping of exact new text to a local path and original run. Unmapped lines are skipped. Inspect placements.json and pass only prepared files to a compatible Premiere import workflow, using the sequence frame rate. Verify the native graphics on the timeline separately from MP4 subtitle tracks.

### Local restoration and review

Run `python ae_source.py manifest.json NEW_DIRECTORY` on trusted local MOGRTs
using the graphic manifest (a JSON array of objects with a path field).
This copies nested AE projects and bundled footage with byte readback and
writes inventory.json. Keep the entire folder private. Native Premiere
templates are skipped. Inspect fonts, plug-ins, footage links, expressions,
layer visibility and animated frames in the matching Adobe host before delivery.

Scene-bank candidates now pass through the comedy hold check after ranking.
Review bank-restraint.json and learned-sound.json. Effects near speech at
their shifted times, outside the program, inside protected intervals or
closer than five seconds to another eligible suggestion stay on hold.
Use cue_selection.compare_passes on two audit row lists to inspect alternative
wording. This directional check flags missing and differing primary cues.

### Candidate review and comparisons

* `script_pairs.pairs` accepts a mapping of episode IDs to paragraph lists.
  Supply blocked targets and excluded episode IDs. Script adjacency alone never
  approves an example. Check exact wording and mark script provenance separately
  from screen evidence. Exclude all revisions of evaluation episodes.
* `shot_alignment.anchors` takes matching grayscale frame grids sampled at the
  same rate. It returns sparse, monotonic visual correspondences. Check them
  visually before comparing words or audio. A matching background alone does
  not establish a matching edit or any measured labor savings.
* `ae_review.jsx` is an experimental local After Effects script for a blank
  session and trusted extractions. Select the extraction directory containing
  inventory.json. It saves new projects and compares layer and key timing on
  reopen. Review dependencies, expressions, fonts, sample files and actual
  transitions manually. This script has syntax checks only.
* Repeated comic lines, early reveals and medical contexts can generate holds.
  Borderline sound matches stay in learned-sound.json with a hold reason.
  The 0.20 threshold favors precision and may miss true events. No automatic
  playback permission is granted by the score.

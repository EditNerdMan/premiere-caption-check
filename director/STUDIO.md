# Broadcast Director Studio 1.0 · local rough cut

[Director 3 · Editorial tools / 방송 편집 도구](DIRECTOR3.md)

[Director 2.0 · Intent and review / 연출 학습 및 검수](DIRECTOR2.md)

[1.1 · Paired learning / 맞춤 연출 학습](LEARNING.md)

An Apple silicon Mac assistant for Korean dialogue. The reference analyzer still works independently. Studio adds Whisper transcription, five caption treatments, collision checks, a separate sound bed and an editable review package. This is an offline editing aid after setup. An optional Premiere Pro 26.x UXP panel assembles a new sequence from the local render.

## Director 1.0 · 빠른 시작

On Apple silicon run Setup.command once, then Quick.command. Drop one local program into Terminal and press Return. The limit is two hours. A complete program can require multiple GB of scratch space. Prefer clean picture. Burned-in captions remain visible. Long programs use a coarser scan. Keep each job in a writable directory. Media and models are local after setup.

**Premiere Pro 2026** · Install [Director26.ccx](Director26.ccx) with Creative Cloud. Open a saved duplicate project. Choose Window → UXP Plugins → Director Studio 26 → Director Studio 26. Select the completed folder containing ready.json. It imports four online clips and creates a new sequence with picture and titles on V1/V2, program and effects on A1/A2. It verifies media paths, start and duration. Save after inspecting. Each run creates another sequence. If a step fails, imports or a partial new sequence may remain. Do not move or replace files after import. XML and plain SRT are independent alternatives. Never stack XML titles and the rendered alpha together.

**한국어** · 최초 설치 후 Quick.command에 영상을 드래그해 Enter를 누릅니다. 결과 폴더에서 index.html을 열고 검토 항목과 상황 자막을 확인하세요. 화면의 수정 사항은 CSV로 저장해야 유지됩니다. 수정본은 Studio.command에서 동일한 영상·구간과 함께 지정합니다. 저장 전 미리보기는 최초 렌더입니다. 프리미어는 복제 프로젝트에서 창 → UXP 플러그인 → Director Studio 26으로 들어가 ready.json이 있는 폴더를 선택합니다. 생성한 시퀀스를 확인한 뒤 직접 저장하세요.

## Capabilities and boundaries

- **0.3** PDF pages 1–24 provide palettes, text font names and sizes, render modes, stroke values, path and bitmap bounds where available. Flattened images cannot recover font identity. No fonts or decorative assets are extracted. A broad vector backing on the first page influences the dialogue treatment. The numbered page option selects accent colors.
- **0.4** --library FOLDER aggregates profile.json files by median height, placement and sound interval. Keep one folder per show. It retains the first profile’s PDF metadata. Use either a library, a saved profile, or a reference with an optional PDF.
- **0.5** Korean turn, reply and reaction cues produce a separate situations.srt. These are editorial prompts. Optional MLX-LM drafts are untrusted suggestions. Use a local Qwen3-compatible model with mlx-lm installed and pass --draft-model PATH, or run `python draft.py suggestions.json MODEL_DIRECTORY drafts.jsonl` in the appropriate environment. Load the JSONL inside the review page. A null entry failed format filtering. No draft is applied without review.
- **0.6** --approved FILE accepts a previously approved edit.csv. Two or more selections in a category set its most frequent design. Without that file, turns and reactions can select the angular or framed treatments. A preference table is not a personalized generative model.
- **0.7** --bank FOLDER analyzes up to 128 eligible WAV effects from a dedicated licensed collection, checking duration (50–2500 ms), onset and spectral centroid. The closest samples to three bands are trimmed and faded, then cached privately. Inspect bank/index.json. Broad folders may select inappropriate sounds. Use --fx FOLDER for manually assigned low/mid/high WAVs.
- **0.8–1.0** The panel creates a separate timeline, and the renderer checks frame counts, file paths, preview sample peak and flags. These checks do not certify loudness, word accuracy, shot continuity or delivery compliance. Read qc.json. quick defaults can be supplied as defaults/profile.json, defaults/terms.json, defaults/approved.csv and defaults/fx/. Optional defaults/model and defaults/llm/bin/python supply a local MLX model directory and interpreter. Keep these folders private.

## Quick start

Use an Apple silicon Mac with Command Line Tools, uv and free space for the Python environment, model and renders. From the director folder run `bash Setup.command` once. This downloads packages, Python and MLX Whisper large-v3-turbo weights. Review the third-party terms for your use. Then run `bash Studio.command`. Drag a source file into Terminal at the first prompt. Press Return for defaults on the remaining prompts, or supply your own reference, PDF, effects, edit list, glossary and range.

For a reproducible 45-second test on your own media:

```bash
export MODEL="$(cat .model)"
.venv/bin/python studio.py input.mov take1 --ref ref.mp4 --seconds 45
.venv/bin/python studio.py input.mov take2 --profile take1/profile.json --edit take1/edit.csv --seconds 45
.venv/bin/python test_studio.py
```

Use a fresh output folder each time. The target must be local with audio. Prefer clean, horizontal SDR picture and a dialogue mix. Uses the first audio stream, 48 kHz stereo, 1920×1080 letterboxed H.264 proxy and nearest supported constant frame rate. Use **1–7200 seconds per pass**, starting at --start seconds. All times start at zero in the new sequence. Review variable frame rates, offsets, multichannel audio, rotation, and HDR separately. Do not master from the proxy.

## 검토와 편집

1. **입력**　Studio.command를 실행하고 원본을 끌어 넣습니다. 분석용 레퍼런스는 로컬 영상, 직접 연결되는 HTTPS MP4·MOV·M4V, 기존 analysis.json 또는 profile.json입니다. 영상은 처음 120초를 분석합니다. 웹페이지·유튜브 주소와 리디렉션은 지원하지 않습니다. [분석 범위](README.md)를 확인하세요. 권한이 있는 자료만 사용하세요.
2. **디자인**　PDF는 앞 24쪽의 주요 유채색을 추출합니다. 사진이 많다면 --page 2처럼 한 페이지를 지정하세요. 기존 profile.json에는 PDF를 중복 지정하지 않습니다. 원본 폰트·로고·애니메이션 복제 기능은 없습니다. styles.jpg에서 1번 어두운 띠, 2번 밝은 상자, 3번 외곽선, 4번 사선, 5번 테두리 시안을 비교하세요. --design 2로 첫 렌더를 통일할 수 있습니다.
3. **검토**　index.html에서 대사를 누르면 해당 구간을 재생합니다. 영상에 이미 자막이 있으면 기존 글자와 새 자막이 함께 보입니다. 10분 이하는 0.4초, 긴 영상은 1초 간격으로 글자와 얼굴을 검사하므로 빠른 컷은 놓칠 수 있습니다. --exclude 0.1 0.7 0.8 0.3으로 왼쪽·위·너비·높이 비율을 지정해 보호할 수 있습니다. collision은 겹침, vision은 표본 부족, speed는 짧거나 빠른 자막, ASR은 낮은 인식 신뢰도, terms는 사전 적용입니다. 경고가 없어도 고유명사·숫자·부정어와 문맥을 검수하세요.
4. **수정**　edit.csv를 UTF-8로 저장하고 같은 원본과 시작·길이를 다시 지정합니다. start는 포함, end는 제외하는 프레임 번호입니다. text, kind(talk/focus/question), design(1/2/3/4/5), sound(off/auto/low/mid/high)를 수정하세요. x·y·peak·check는 결과 열이며 다시 계산합니다. 처음부터 자동 선택하려면 design을 비우고 sound를 auto로 바꾸세요. 교정 사전은 UTF-8 JSON 객체입니다. 예를 들어 `{"예시 프로잭트":"예시 프로젝트"}`처럼 충분히 긴 구절로 지정하세요. 한 번만 치환하고 표시합니다.
5. **효과음**　레퍼런스에서 글자와 가까운 음향 변화의 빈도와 대역을 참고합니다. 대사·배경음과 분리한 원본 효과음은 아닙니다. 기본은 짧은 합성 노이즈입니다. 직접 사용할 권리가 있는 low.wav, mid.wav, high.wav를 한 폴더에 넣으면 각 파일 앞 0.55초까지 사용합니다. 원음의 근처 RMS로 크기를 추정해 효과음 트랙의 샘플 피크를 −18 dBFS 이하로 제한합니다. --mute는 효과음만 끕니다. 미리듣기 리미터는 분리 트랙에 적용되지 않습니다. 방송 납품 전 대사 명료도·라우드니스·트루피크를 별도로 측정하세요.
6. **Premiere Pro 2026**　복제 프로젝트로 titles.mov를 영상 위에, effects.wav를 빈 오디오 트랙에 놓고 선택한 구간의 첫 프레임에 맞춥니다. 일반 자막 트랙은 captions.srt를 대신 쓰세요. 시험용 Director.xml은 새 시퀀스용이며 절대 경로를 사용합니다. 폴더를 이동하면 재연결이 필요합니다. 카드와 투명 영상을 중복으로 올리지 마세요. XML 가져오기와 알파 해석은 Premiere 실기 확인이 필요합니다.

The profile stores aggregate heuristics and optional PDF object geometry, not trained model weights. The editable package includes private picture, audio, speech, positions and paths. Keep the whole output off public repositories. The automatic emphasis rules use Korean phrasing and punctuation. They do not write unsourced commentary. Effects and titles are suggestions. Check all dialogue and mixes before delivery.

## Validation scope

A private 24-minute 29.97 fps program was processed with staged inputs and a cached OCR pass. All 43,158 decoded alpha frames matched the cue schedule. A test harness calling the same sequence builder inside Premiere Pro 26.0.2 reported four online tracks of equal duration, three seek positions and a saved duplicate project. The shipping folder picker was opened but its selection flow was not verified end to end. The XML path check does not establish successful XML import. The 30–60 minute range is supported by the input limits but not field-tested. PDF geometry was tested with synthetic vector artwork. No media is included.

Run `.venv/bin/python -m unittest` from this folder on macOS. When the picture and audio tails differ by up to two frames and no more than 100 ms, Studio trims or pads the audio tail and records the sample count in tail.json. Larger mismatches stop the job. This does not correct drift.

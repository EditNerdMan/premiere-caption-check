# Broadcast Director Studio 0.2 · local rough cut

An Apple silicon Mac assistant for Korean dialogue. The reference analyzer still works independently. Studio adds Whisper transcription, three caption treatments, collision checks, a separate sound bed and an editable review package. This is an offline editing aid after setup. It does not control a running Premiere session.

## Quick start

Use an Apple silicon Mac with Command Line Tools, uv and free space for the Python environment, model and renders. From the director folder run `bash Setup.command` once. This downloads packages, Python and MLX Whisper large-v3-turbo weights. Review the third-party terms for your use. Then run `bash Studio.command`. Drag a source file into Terminal at the first prompt. Press Return for defaults on the remaining prompts, or supply your own reference, PDF, effects, edit list, glossary and range.

For a reproducible 45-second test on your own media:

```bash
export MODEL="$(cat .model)"
.venv/bin/python studio.py input.mov take1 --ref ref.mp4 --seconds 45
.venv/bin/python studio.py input.mov take2 --profile take1/profile.json --edit take1/edit.csv --seconds 45
.venv/bin/python test_studio.py
```

Use a fresh output folder each time. The target must be local with audio. Prefer clean, horizontal SDR picture and a dialogue mix. Uses the first audio stream, 48 kHz stereo, 1920×1080 letterboxed H.264 proxy and nearest supported constant frame rate. Use **1–600 seconds per pass**, starting at --start seconds. All times start at zero in the new sequence. Review variable frame rates, offsets, multichannel audio, rotation, and HDR separately. Do not master from the proxy.

## 검토와 편집

1. **입력**　Studio.command를 실행하고 원본을 끌어 넣습니다. 분석용 레퍼런스는 로컬 영상, 직접 연결되는 HTTPS MP4·MOV·M4V, 기존 analysis.json 또는 profile.json입니다. 영상은 처음 120초를 분석합니다. 웹페이지·유튜브 주소와 리디렉션은 지원하지 않습니다. [분석 범위](README.md)를 확인하세요. 권한이 있는 자료만 사용하세요.
2. **디자인**　PDF는 앞 24쪽의 주요 유채색을 추출합니다. 사진이 많다면 --page 2처럼 한 페이지를 지정하세요. 기존 profile.json에는 PDF를 중복 지정하지 않습니다. 원본 폰트·로고·애니메이션 복제 기능은 없습니다. styles.jpg에서 1번 어두운 띠, 2번 밝은 상자, 3번 외곽선 시안을 비교하세요. --design 2로 첫 렌더를 통일할 수 있습니다.
3. **검토**　index.html에서 대사를 누르면 해당 구간을 재생합니다. 영상에 이미 자막이 있으면 기존 글자와 새 자막이 함께 보입니다. 0.4초 간격으로 글자와 얼굴을 검사하므로 빠른 컷은 놓칠 수 있습니다. --exclude 0.1 0.7 0.8 0.3으로 왼쪽·위·너비·높이 비율을 지정해 보호할 수 있습니다. collision은 겹침, vision은 표본 부족, speed는 짧거나 빠른 자막, ASR은 낮은 인식 신뢰도, terms는 사전 적용입니다. 경고가 없어도 고유명사·숫자·부정어와 문맥을 검수하세요.
4. **수정**　edit.csv를 UTF-8로 저장하고 같은 원본과 시작·길이를 다시 지정합니다. start는 포함, end는 제외하는 프레임 번호입니다. text, kind(talk/focus/question), design(1/2/3), sound(off/auto/low/mid/high)를 수정하세요. x·y·peak·check는 결과 열이며 다시 계산합니다. 처음부터 자동 선택하려면 design을 비우고 sound를 auto로 바꾸세요. 교정 사전은 UTF-8 JSON 객체입니다. 예를 들어 `{"예시 프로잭트":"예시 프로젝트"}`처럼 충분히 긴 구절로 지정하세요. 한 번만 치환하고 표시합니다.
5. **효과음**　레퍼런스에서 글자와 가까운 음향 변화의 빈도와 대역을 참고합니다. 대사·배경음과 분리한 원본 효과음은 아닙니다. 기본은 짧은 합성 노이즈입니다. 직접 사용할 권리가 있는 low.wav, mid.wav, high.wav를 한 폴더에 넣으면 각 파일 앞 0.55초까지 사용합니다. 원음의 근처 RMS로 크기를 추정해 효과음 트랙의 샘플 피크를 −18 dBFS 이하로 제한합니다. --mute는 효과음만 끕니다. 미리듣기 리미터는 분리 트랙에 적용되지 않습니다. 방송 납품 전 대사 명료도·라우드니스·트루피크를 별도로 측정하세요.
6. **Premiere Pro 2026**　복제 프로젝트로 titles.mov를 영상 위에, effects.wav를 빈 오디오 트랙에 놓고 선택한 구간의 첫 프레임에 맞춥니다. 일반 자막 트랙은 captions.srt를 대신 쓰세요. 시험용 Director.xml은 새 시퀀스용이며 절대 경로를 사용합니다. 폴더를 이동하면 재연결이 필요합니다. 카드와 투명 영상을 중복으로 올리지 마세요. XML 가져오기와 알파 해석은 Premiere 실기 확인이 필요합니다.

The profile stores aggregate heuristics, not trained model weights. The editable package includes private picture, audio, speech, positions and paths. Keep the whole output off public repositories. The automatic emphasis rules use Korean phrasing and punctuation. They do not write unsourced commentary. Effects and titles are suggestions. Check all dialogue and mixes before delivery.

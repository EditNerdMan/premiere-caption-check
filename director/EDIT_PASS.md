# Studio editorial pass · 로컬 자막 연출

This optional command works inside an existing Director Studio installation. Use only footage and sound libraries cleared for the project. No uploads or external AI calls. Work from a copy of a rough-cut package with picture.mp4, program.wav (original audio), words.json, cuts.json and vision.json. Use 1920 × 1080 progressive video starting at zero, 30000/1001 fps and stereo PCM16 at 48 kHz. Keep the original programme mix separate from any existing effects and music tracks.

## Draft

Run from the installed folder. Use new destinations.

```sh
.venv/bin/python -B edit_pass.py "/path/Rough" "/path/Plan.json"
```

Inspect the script and source notes. The Korean rules use speech gaps, adjacent questions, unit qualifiers and recurring construction patterns. Word confidence is fallible. Check names, numbers, negatives and changes of speaker. These are editorial suggestions, not verbatim captions. Scripts can be authored manually for a clean picture.

Each script item contains in/out seconds, role, text and optional short label. Roles are speech, turn, question, reply, figure and feature. A protection interval contains two times and a normalized left, top, width and height rectangle. Keep entries ordered, non-overlapping and inside the clip.

```json
{
  "script": [
    [1.0, 3.5, "question", "출발까지 몇 분?", ""],
    [4.0, 6.0, "figure", "약 12분", "남은 시간"]
  ],
  "protect": [[1, 6, [0.4, 0.3, 0.2, 0.5]]]
}
```

## Render after review

```sh
.venv/bin/python -B edit_pass.py "/path/Rough" "/path/Output" --approved "/path/Plan.json"
```

Use Watch.mp4 and DirectorMix.xml for the levelled audition. Director.xml is the raw editable audio layout. NativeMix.xml omits graphics for separate captions.srt import. Keep media paths intact. Check audit.json, level.json, story.json and timing.json. A HOLD requires correction. REVIEW still requires editorial sign-off.

Effect hits use local assets and are proposed from cuts, reaction words, speech gaps and relative energy. Missing speech can cause false positives. Empty transcripts disable effect rendering. No rights or delivery approval is inferred. No reference timing is read. Timing accuracy does not establish sound selection or mix quality.

## 한국어 사용 안내

설치 폴더에서 가편 분석 결과를 입력해 첫 번째 명령으로 대본을 제안받습니다. notes의 원문과 비교해 script의 표현과 시간을 고친 뒤 두 번째 명령으로 새 폴더에 출력합니다. 얼굴과 글자 외에 손이나 소품을 지키려면 protect에 시간과 보호 영역을 추가하세요. 자막이 이미 박힌 가편은 중복 표시를 확인하세요.

시사본은 Watch.mp4입니다. 음량 보정본은 DirectorMix.xml, 원음과 효과음을 따로 편집할 때는 Director.xml을 가져옵니다. 대사 검출 누락과 효과음 타이밍은 청취 검수가 필요합니다. 원본 삭제나 고객 납품을 자동으로 수행하지 않습니다.

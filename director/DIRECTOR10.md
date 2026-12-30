# Director Studio 10 RC · 방송 초벌 편집 검수판

## 시작하기

Apple silicon Mac에서 새 폴더에 소스를 풀고 uv와 Xcode Command Line Tools를 준비합니다. Install.command는 Swift 프로그램을 빌드하고 Python 라이브러리와 받아쓰기 모델을 다운로드합니다. 이전 설치는 유지하세요. 앱은 폴더 안에서 사용합니다. 개인 학습 데이터와 효과음 라이브러리는 포함되지 않습니다.

가편을 지정하고 초벌 연출을 켠 뒤 처리할 초 수를 입력합니다. 영상 전체를 처리할 때는 재생 시간 이상을 지정합니다. 음원이 이미 믹스된 경우 추가 효과음은 꺼 두세요. 자동 시험용 효과음은 분리 대사와 사용 권한이 있는 라이브러리를 준비한 뒤 확인합니다.

- 디자인 검수는 Director.xml을 새 프로젝트로 가져옵니다. 자막은 이미지입니다.
- 문구 편집은 Native.xml로 별도 프로젝트를 만들고 captions.srt를 가져와 자막 트랙을 생성합니다. 기본 자막 위치와 화면 그래픽이 겹칠 수 있습니다. native-risk.json에서 검토 대상 번호를 확인합니다.
- monitor.mp4는 모니터링용입니다. 별도 levelled.wav를 사용할 때는 프로그램 및 효과음 트랙을 중복 재생하지 마세요. 방송사별 납품 규격은 별도로 점검합니다.

## Local workflow

Use the installed Python environment inside the director folder. The bundled UXP helper remains the previous generation. XML and SRT interchange are the tested paths.

### 9.1 · Recover unresolved cues

```sh
python align.py picture.mp4 dialogue.wav alignment.json
python recover.py picture.mp4 dialogue.wav alignment.json original.json new-review --fps 29.97002997 --frames 30000
```

Use the same sources in both steps and the actual frame count. Supply all voice-clock cues as described in [Director 9](DIRECTOR9.md). The second pass searches ±200 seconds and checks high-frequency energy at 5 ms intervals. Review ambiguous sections, missing audio, time order and linked effects. The algorithm cannot prove that the dialogue or translation is correct.

### 9.2–9.5 · Writer review, scene effects, mix and style

```sh
python writerref.py reference.hwpx writer-cues.json comparison.json
python supervisor.py approved.json styles.json
python supervisor.py timed-reference.json scores.json --generated writer-cues.json --fps 25
```

The HWPX adapter reads the first line after supported Korean situation headings. It reports nearest text similarity without inferring timecodes. Timed reference rows need start and text. For design learning, review approval.json and explicitly set approved to true on accepted choices only. The style file contains aggregate design votes by role. Use it with the desktop approved-style picker. Supply clean examples separately from evaluation material.

Visual cues use scene cuts, multiple faces and mouth movement as heuristics. They do not infer identity or emotion. Music ducking adapts to bed power and cut proximity only with a separate music stem. Learned timing and effects depend on locally supplied profiles and assets.

### 9.6–9.8 · Native captions, unattended passes and timing

```sh
python nativecheck.py saved.prproj ready.json
python nativecheck.py saved.prproj ready.json --retry separate.srt
python checkout.py package report.json
python benchmark.py session.json
```

The native check expects one sequence, one caption track and zero-based frame coordinates in a compatible gzip Premiere project. Never patch a project in place. Retry only when the last end alone is exactly one frame early and the timeline has spare room. Reimport into another project, save and compare again. At the sequence boundary keep the warning. Use [sessions.html](sessions.html) locally to time equivalent manual and assisted deliveries. Browser input simulations do not measure overall editor productivity.

### 9.9–10.0 · Integrity and release limits

```sh
python integrity.py package manifest.json
python integrity.py package manifest.json --restore new-folder
```

Keep the manifest outside the package. Restore verifies source and copy before rebasing both XML files. Import the new XML after relocation. Previously saved Premiere projects still use their original paths. Do not use packages containing external links.

This is an evaluation build. It uses local ad hoc signing. Independent installation on customer machines, notarization and editorial acceptance are outstanding. Automated checks cannot certify broadcast delivery. In a local comparison, none of 31 draft titles exactly matched the selected untimed writer lines. Review speech, names, phrasing, timing, readability, existing graphics and audio by hand.

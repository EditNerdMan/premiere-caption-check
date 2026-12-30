# EditNerdMan Director Studio

[Director Studio 10 RC · Broadcast rough cuts / 방송 초벌 편집 검수판](DIRECTOR10.md)

[Director Studio 9 RC · Dialogue alignment / 대사 싱크](DIRECTOR9.md)

[Director Studio 8 RC · Guide effects and approval workflow / 효과음 검수·선택 출력](DIRECTOR8.md)

[Director Studio 7 Beta 1 · Install and evaluate / 평가판 설치 안내](DIRECTOR7.md)

[Director Studio 6 RC1 · Evaluation / 방송 구성안·자료 대조·음량 검수](DIRECTOR6.md)

[Director Studio 5 · Script and mix review / 가편본 제작 검토](DIRECTOR5.md)

[Director Studio 4 · macOS desktop preview](DIRECTOR4.md)

[Director 3 · Editorial tools / 방송 편집 도구](DIRECTOR3.md)

[Director 2.0 · Intent and review / 연출 학습 및 검수](DIRECTOR2.md)

[1.1 · Paired learning / 맞춤 연출 학습](LEARNING.md)

[Director Studio 1.0 · Local rough cuts / 가편집 도구](STUDIO.md)

**macOS · Korean + English OCR · local review**
[한국어 사용법](#사용법)

A separate Mac tool for reference analysis. It makes an interactive HTML report and JSON from a local video or a direct video URL. No Premiere installation, Python, model download or service account is needed for analysis. Tested on Apple silicon with macOS 26.3 and Swift 6.3. The report interface is in Korean.

## Run

Install Apple's command line developer tools if needed. From this folder:

```bash
bash Start.command
# Or use the CLI
bash build.sh
./director "/path/to/reference.mov" review 0 60 0.5
open review/index.html
```

Arguments are input, **new** report directory, start in seconds, duration (up to 7200 seconds, clamped to the video) and sampling interval (0.2–5 seconds). Use a directory with an existing parent. The defaults cover the first minute at 2 samples per second. Longer videos take time. Start with a short section. Use local H.264/AAC MP4 for best compatibility. Other formats depend on AVFoundation. The browser player requires a compatible codec.

For a permitted direct HTTPS .mp4, .mov or .m4v file (512 MiB max), paste the URL instead of a file path. It is fetched once into a temporary file and removed on normal exit. The remote host receives the request. No redirects, logins, playlists, video-platform watch pages or DRM bypass. HTTP is restricted to 127.0.0.1 for fixture tests. Avoid credentials and private URLs. Local files are never sent to a service.

## Read the results

- Vision locates text. Top banners, tiny regions and low-confidence matches are filtered. Successive similar detections are grouped. Style bins indicate lower captions, large text or in-frame text. Normalized top-left coordinates and two sample colors describe the region. They do not recover layers, exact fonts, motion or original colors.
- The first audio track is mixed to mono at 24 kHz. A 20 ms RMS jump over the recent median (>10 dB), onset slope and sample peak gate locate transient candidates. Low, mid and high are simple filter estimates. Detections closer than 180 ms compete. Peaks refer to the decoded mix, not isolated SFX, LUFS or gain settings. Speech, laughter and music may trigger alerts.
- A nearby match links a transient to the nearest first text detection within ±350 ms. This is not proof of an edit decision. Sampling can miss short captions or shift apparent timing. Use a tighter interval for timing review.
- Reconnect the same local video in the report, select an event, play from 0.5 s before it and mark keep, reject or pending. Export CSV before closing. Reports contain timing, region and level metadata, without source URL, transcript, images or audio. Keep them private when appropriate.

Run `bash test.sh` for local fixture checks with ffmpeg and Python 3. The script serves a generated test clip from a temporary loopback directory. It leaves test results in that directory.

## 사용법

1. Mac에서 이 폴더의 **Start.command**를 엽니다. 첫 실행 때 Swift로 빌드합니다. 내려받은 파일의 실행 권한이 없다면 터미널에서 이 폴더로 이동해 위 명령을 실행하세요.
2. **영상 파일**이나 **HTTPS 링크**를 선택합니다. 직접 사용할 수 있는 공개 MP4·MOV·M4V 주소만 지원합니다. 512 MiB를 넘는 영상이나 시청 페이지는 권한이 있는 로컬 파일로 준비하세요. 링크는 영상 전체를 임시로 받으므로 짧은 구간을 선택해도 전송량은 같습니다.
3. 시작 초, 분석 길이, 표본 간격을 공백으로 구분합니다. 예를 들어 `180 12 0.5`는 3분부터 12초 동안 초당 2장을 분석합니다. `0 7200 1`은 처음부터 최대 2시간까지 초당 1장입니다.
4. 저장 위치를 선택하면 새 폴더에 **index.html**과 **analysis.json**이 생깁니다. 보고서에서 **원본 영상 연결**로 같은 로컬 파일을 열고 시간대나 목록을 클릭하세요. 연결 파일의 일치 여부는 직접 확인하세요.
5. 위치 상자와 후보별 레벨을 보며 **앞 0.5초부터 재생**으로 확인합니다. **채택·제외·보류** 판단은 **CSV 내보내기**로 저장하세요. 브라우저를 닫으면 저장하지 않은 판단은 사라집니다.

상단 로고 영역은 기본적으로 제외합니다. 색상은 영역 안의 대표색과 대비색 추정치입니다. 한 자막을 여러 영역으로 감지하거나 짧은 자막을 놓칠 수 있습니다. 음향 후보에는 대사·음악·웃음도 섞입니다. 효과음 분리, 원본 에셋 복원, 자동 재사용, Premiere 편집은 이 단계에 포함되지 않습니다.

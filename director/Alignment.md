# Director Studio 8.1 · 영상과 대사 싱크 진단

가편 영상과 대사 WAV를 선택하고 **영상·대사 싱크 진단**에서 보고서를 저장할 폴더를 고릅니다. 시간은 미디어 시작부터 센 초입니다. 양수는 같은 소리가 WAV에서 더 늦게 나온다는 뜻입니다. 예를 들어 영상 500초에 offset_s가 +22이면 WAV 522초를 들어 보세요.

## Reading the report

Run `python align.py roughcut.mov dialogue.wav new-report.json` in the director environment. The output path must be new. The report contains timing data only. Source media and timelines are never modified.

* Windows use 12 seconds of mono log energy sampled every 20 ms. The search covers ±50 seconds. Long inputs require enough memory to decode one mono track.
* A match needs correlation ≥0.58 and a lead of ≥0.12 over peaks outside ±0.5 s. A span needs two adjacent matches within 81 ms of its initial offset.
* Compare adjacent spans in changes. The two times bound a region to inspect, without identifying a frame-exact cut. Changes of 120 ms or less are omitted. A quiet section, a repeated cue, or a short tail can require review. No changes with poor coverage is inconclusive.
* Confirm speech consonants and lip movement on both sides before moving any cues. Do not apply a single offset across an edit.

# Director Studio 9 RC

## 가편에서 초벌 검토까지

1. Install.command로 별도 폴더에 설치합니다. 가편 영상과 처리 길이를 고릅니다. 분리 대사가 있으면 대사 WAV도 선택합니다.
2. 시간차가 의심되면 영상·대사 싱크 진단을 먼저 실행합니다. 공통 소리가 있는 경우에만 대사 싱크 자동 보정을 켭니다. 불일치 구간에 가편 소리가 섞이면 추가 효과음을 끄고 배경음 합성을 중단합니다.
3. 초벌 연출을 켜고 새 폴더에 출력합니다. 상황 자막과 효과음 검토 파일에서 근거 문장과 타이밍을 살펴보세요. 제안 자막은 자막 트랙에 자동 삽입되지 않습니다.
4. monitor.mp4에서 검토하고 Premiere에서 Director.xml을 새 프로젝트로 불러옵니다. 레벨 조정본을 쓰려면 기존 오디오를 음소거하고 levelled.wav를 시작점에 맞춰 주세요. 소스 폴더를 유지하세요.
5. REVIEW에도 사람이 확인해야 할 대사·속도 경고가 남을 수 있습니다. 입 모양과 겹침, 효과음 적합성, 납품 규격을 확인합니다.

## Pipeline and boundaries

- 8.2 — Use --conform with a separate voice track. Stable windows use the corresponding stem samples with 12 ms edge fades. Unmatched sections use guide audio. ASR runs on the resulting program. This requires audio on the picture. Full reference decodes and temporary PCM tracks need memory and disk space.
- 8.3 — --roughcut generates short extractive Korean captions and context in writer-cues.json plus a separate SRT. Uncertain readings are skipped. Review numbers and speaker attribution.
- 8.4 — Rhythm profiles learned from prior aligned examples supply candidate timing. Word boundaries, speech activity and a six-second minimum gap filter the shortlist. Source and support are visible in roughcut-fx.json. No new training data ships in the repository.
- 8.5 — Monitor mixing attenuates effects during speech and reports active blocks. Thresholds are for audition. Check the delivery specification before using a mix.
- 8.6 — Import Director.xml as a new project for picture, per-caption graphics, stereo program channels and an effects stem. Monitor ducking is printed separately. XML graphics are still images.
- 8.7 — Split long fresh cues at supported word starts. Locked edits and speaker rosters bypass automatic splitting.
- 8.8 — Export review and placement JSON separately when reusing voice-clock cues. Preserve unresolved originals for manual placement.
- 8.9 — Run checkout.py on the package and inspect conform.json for fallback frames. A technical pass does not certify editorial decisions.
- 9.0 — Desktop controls combine these paths. Automatic effects require explicit opt-in and a separate speech stem in the desktop app.

### Reuse existing voice-clock captions

```sh
python align.py picture.mp4 voice.wav report.json
python conform.py report.json input.json new-folder --fps 25 --frames 10000
```

Supply sorted rows with integer start and exclusive end in frames, text, and optional fxSeconds in seconds. Use the same frame rate for input and output. Only one offset must fit the entire caption and linked effect. Cuts, overlaps, ambiguous matches and a 100 ms boundary guard route cues to review.json. placed.srt covers accepted captions only. placed.json includes linked effect times. No source or active sequence is overwritten.

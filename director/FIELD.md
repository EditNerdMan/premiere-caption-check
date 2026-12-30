# Director Studio · Reference conform

**For local editorial review on macOS.** Work on copies. Use material for which you have editing rights. This optional command runs alongside the existing app. It never sends media to a server.

1. In Director Studio, process the original 1920 × 1080 rough cut with its own audio. Use the rough cut option and keep the complete output folder.
2. Choose a reference master with audio. Use isolated dialogue and music from **that same master timeline**, in 48 kHz stereo PCM16 WAV. Check their start times and channel assignments. The optional effects stem must share the same clock. An offset within the stems themselves cannot be inferred by matching the master picture.
3. In Terminal, from the installed folder, use a new destination. Keep the folder structure unchanged after XML import.

```sh
.venv/bin/python -B fieldmix.py "/path/Rough" "/path/final.mp4" "/path/voice.wav" "/path/music.wav" "/path/Review" --effects "/path/effects.wav"
```

Omit the last two arguments for timing proposals without an effects reference. The command checks for unique nearby audio matches and compares two picture samples per second. It falls back to the original guide outside accepted spans. This does not guarantee lip sync. Check every transition. A music bed may already exist in the guide.

| File | Review use |
| --- | --- |
| Mix.xml | Proposed graphics and stereo levelled mix. Confirm level.json before use. |
| Stems.xml | Editable graphics, programme L/R, mono effects, music L/R. Raw levels. Mix these tracks again in the editor. |
| Speech.xml + speech-all.srt | Import the XML into a separate project, then add subtitles. Includes candidates that may duplicate burnt-in graphics. |
| blocked.json / uncertain.json | Existing text risk and suspect transcription. Check both against the picture and audio. |
| baseline.json / mapped-onsets.json | Timing comparison in accepted regions. Timing adapted to a reference cannot measure independent prediction quality. |
| audit.json | Technical warnings. A REVIEW result still needs editorial sign-off. |

The source rough cut and the reference may have different shot orders. Compare the edit boundaries, names, fast lines and existing titles manually. Keep the original sequence available. Do not sum the levelled mix and the stems.

## 한국어 작업 안내

가편 원음을 유지해 처리한 Director Studio 결과 폴더와 같은 종편 시점의 대사·음악 분리본을 준비합니다. 위 명령의 마지막 효과음 옵션을 생략할 수 있습니다. 대사와 화면이 모두 대응되는 구간에만 분리본을 씁니다. 효과음은 원본의 시작 위치와 주파수 대역을 참고해 설치된 소리로 시안만 만듭니다.

시사용은 Mix.xml, 재믹싱은 Stems.xml을 사용합니다. 편집용 자막 전체는 Speech.xml을 새 프로젝트로 가져온 뒤 speech-all.srt를 별도 자막 트랙에 올립니다. 가편의 임시 자막과 겹칠 수 있습니다. 원본에 박힌 자막을 제거하는 기능은 없습니다. 반초 간격의 화면 비교로 짧은 전환을 놓칠 수 있으니 전환부와 대화 싱크를 확인합니다. 기본 검수 음량은 −24 LUFS이며 납품처의 규격을 별도로 확인합니다.


### Listen to an alternate effects pass

After fieldmix completes with an effects reference, run the following command once.

```sh
.venv/bin/python -B retime_fx.py "/path/Review"
```

This creates Reference/Review.mp4, three XML files and a separate level report. Auditions use stock local cues at reference-derived times. This step checks gaps against word timestamps, so review missing speech, room sound and short cuts. It cannot validate rights or message accuracy. Leave the parent folder in place.

종편 효과음의 위치를 참고한 별도 시안은 위 명령으로 만듭니다. Reference 폴더의 동영상과 XML을 확인하세요. 시작점과 음역을 참고하며 음원 자체를 추출하지 않습니다. 실제 효과음 사용 권한과 검수는 별도로 확인합니다.

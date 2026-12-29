# Director 1.1 · Learn from finished edits

[Director 2.0 · Intent and review / 연출 학습 및 검수](DIRECTOR2.md)

[Studio setup and Premiere 26.x assembly](STUDIO.md) · Apple silicon Mac

## 방송 연출 학습

1. 처음 설치할 때 Setup.command를 실행합니다. 기존 설치라면 가상 환경에 requirements.txt를 다시 설치하세요.
2. 같은 컷의 클린본과 종편본, 네이티브 텍스트 그래픽이 들어 있는 Premiere 프로젝트와 시퀀스 이름, 효과음과 대사·현장음의 개별 WAV를 회차별로 준비합니다. 시작점과 길이를 맞추고 앞뒤 슬레이트를 제거하세요. 클린본에도 믹싱된 효과음이 남을 수 있습니다.
3. Learn.command에 두 편 이상을 입력합니다. 마지막 한 편은 평가에만 쓰므로 다른 편집 버전이나 복사본을 넣지 마세요. 출력은 문서 폴더의 새 Director-Learn 폴더에 저장됩니다.
4. Studio.command에서 새 영상과 동기화된 대사·현장음 WAV, 학습한 profile.json, 사용 권한이 있는 효과음 폴더를 선택합니다. 기본값은 첫 60초입니다. 전체 길이를 초 단위로 입력하면 본편을 처리합니다. 맞춤 프로필에서 분리 음원이 없으면 효과음을 끕니다. Quick.command도 이 경우에 해당합니다.
5. index.html과 edit.csv에서 고유명사, 상황 자막 후보, 얼굴 가림, 효과음 크기를 확인합니다. 상황 자막은 별도 제안입니다. 승인한 문구만 편집본에 반영하세요. Premiere에서는 새 테스트 프로젝트에 조립하고 원본 프로젝트는 보존하세요.

## Reproducible local run

Run from this directory after setup. Pass a JSON array with at least two distinct episodes. Each object has these keys.

    {"sequence":"Episode A","project":"/local/edit.prproj","clean":"/local/a-clean.mxf",
     "master":"/local/a-master.mxf","effect":"/local/a-fx.wav","speech":"/local/a-dialog.wav","sampling":"cue"}

    .venv/bin/python learn.py episodes.json NEW_FOLDER

Use unique sequence names. A single project may contain several episodes. The wizard uses cue sampling. Omitting sampling selects a regular scan. Use one method throughout a comparison. Keep all input and output files private. The profile stores aggregate statistics including font names. Measurements, drafts and review files can reveal production details.

The reader targets gzip Premiere XML with supported text graphics. Flattened titles, nested content and some project versions may be missed. Cue sampling compares aligned frames near graphic midpoints. Overlaps, compression, grades and logos can confound the estimated region. Verify scene alignment manually. Duplicate file checks cannot detect re-exports.

The model groups Korean text by surface cues and length, backing off to a broader category below 16 examples and to global statistics below 8. It estimates position, size, color, font preference and one of five treatments. Installed fonts take precedence among ranked candidates. See decisions.json for fallback flags. Brackets, short text, voice activity and height supply weak situation labels. The effect stem supplies transient candidates from 160 ms before to 340 ms after a graphic starts. The renderer uses local sounds with learned spacing, frequency band, timing and level constraints. Multiple graphics can share a hit.

holdout.json compares the frozen model against global statistics on matched reference graphics in the final episode. Higher styleAgreement is better. Lower yMAE (fraction of frame height) and lower Brier scores (squared probability error) are better. These measure proxy labels on existing graphics. They do not measure transcription accuracy, semantic quality, final rendering overrides or mix compliance. Listen and inspect before delivery.

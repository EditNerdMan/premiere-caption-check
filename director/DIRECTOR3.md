# Director Studio 3 · Premiere 26.x

[Setup](STUDIO.md) · [Learn a local profile](LEARNING.md) · [Review workflow](DIRECTOR2.md) · [Panel installer](Director26.ccx)

## 빠른 시작

1. Mac에서 Setup.command로 설치합니다. 이전 버전은 별도 패널로 유지할 수 있습니다. Premiere Pro 26.x에서 Director Studio 3을 엽니다.
2. Studio.command에 영상과 같은 편집의 대사·현장음 WAV, 기존 학습 profile.json, PDF 및 사용 권한이 있는 짧은 효과음 폴더를 지정합니다. 검토할 구간을 초 단위로 입력합니다. 전체 본편은 기본 60초를 변경하세요.
3. 아래 구조의 UTF-8 JSON 파일을 만들어 교정 사전으로 지정합니다. 예시는 가상 표기입니다. 일반 단어와 혼동하기 쉬운 이름은 approvedNames에 넣지 마세요.
4. 출력 폴더의 index.html에서 원문과 교정 결과를 확인합니다. 수정 CSV를 저장한 뒤 같은 입력과 구간으로 다시 렌더합니다. 검수 시작과 경과 시간 확인 버튼은 대기 시간도 포함합니다.
5. 복제 프로젝트에서 패널로 결과 폴더를 조립합니다. 경고 이동 후 본문을 확인합니다. 편집용 SRT는 프로젝트로 가져온 뒤 시퀀스 시작점에 배치하고 겹쳐 보이는 투명 자막을 끕니다. MOGRT 시험은 별도 시퀀스에 하나만 넣습니다. 문구와 길이 검증 결과를 보고 필요한 항목은 속성에서 직접 수정합니다.

## Glossary

    {
      "version": 3,
      "terms": {"가 편집": "가편집"},
      "places": {"노을 역": "노을역"},
      "cast": {"하라미": "하람이"},
      "approvedNames": []
    }

Use an alias map for each category. Name substitutions require a supported Korean suffix or explicit approval of the alias. Other matches remain flagged for review. Only use aliases confirmed for this production. The longest eligible phrase wins. Plain legacy dictionaries still use the older literal substitution path. All names and production files should stay local.

## Scope

|Stage|Implementation and limits|
|---|---|
|2.1|Local terms, places and cast aliases with original and revised values in changes.json.|
|2.2|PDF text and object bounds, vector font hints, example image accent sampling and Korean centering guidance. Example crops can pick up background colors. This does not reconstruct a complete artwork or licensed font.|
|2.3|Adjacent speech, repetition and pause cues feed proposals and optional local drafts. Review every suggestion before use.|
|2.4|Mark quiet intervals and short bursts. Snap selected reaction hits to nearby speech rises within 200 ms. Repeated rises may be applause or speech. They do not establish laughter or emotion.|
|2.5|Timed transparent titles plus editable SRT import and a separate single-cue MOGRT trial. A compatible local template is required. Choose a template without audio and check text and timing before saving. Automatic text replacement is not guaranteed in 26.x.|
|2.6|Measure paired review sessions on unseen episodes. The timer includes idle time.|
|2.7–2.9|Inspect changes and undo or restore them in the browser. Check cue text in the panel and isolate the graphics trial from the assembled sequence.|
|3.0|Run the workflow from Studio.command, review the outputs and use the separate Director Studio 3 panel for assembly.|

## Measuring time

Use matched jobs and the same deliverable standard. Include review, corrections and export in both arms. Track machine waiting separately if measuring active effort. Counterbalance order and repeat. Save a private JSON array with one unique ID per pair. Example only:

    [{"id":"sample","baselineSeconds":600,"assistedSeconds":480,"sameDeliverable":true}]

Run python3 benchmark.py sessions.json. The percentage uses total elapsed seconds across all pairs. Browser replay or an isolated operation cannot establish whole-episode savings for a human editor.

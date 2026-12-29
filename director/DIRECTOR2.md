# Director Studio 2 · Broadcast rough cuts

[Director 3 · Editorial tools / 방송 편집 도구](DIRECTOR3.md)

An Apple silicon Mac workflow for Korean programmes. Generate locally, review the proposed treatment and assemble in a disposable Premiere Pro 26.x project. The optional UXP panel uses a separate ID from the original Director Studio 26.

## Run

1. Run Setup.command in a clean checkout. The new Swift detector must be rebuilt for animal and attention fields. See [installation](STUDIO.md) and [paired sources](LEARNING.md).
2. Use Learn.command with distinct episodes. The last episode is reserved for evaluation. The intent layer learns only from earlier episodes. The holdout scores describe the original graphic classifier, before role heuristics and placement. Do not interpret them as scores for the final edit.
3. Run Studio.command with a target video, aligned speech stem, profile.json and a folder of licensed WAV effects. An optional PDF may accompany a profile. Start with 60 seconds. Set the requested duration in seconds for a full episode. Profile mode suppresses added effects without an isolated speech stem.
4. Open index.html and inspect the decisions, warning filter and context proposals. If generated, load drafts.jsonl for optional alternatives. A valid draft may still be untrue. Check names and dialogue. Edit and export revised.csv. Render again using the same source and time range for the changes to take effect. CSV revisions specify sound bands, so check transient timing on the new render.
5. Install [Director26.ccx](Director26.ccx), open Director Studio 2 in Premiere 26.x and select a completed output directory. The panel imports four files and creates a new sequence. V1 is picture, V2 transparent titles, A1 programme and A2 effects. Next and previous jump to flagged starts in the assembled sequence during this session. Save manually after review. Rebuild after editorial timing changes.
6. Use Feedback.command only with an approved revised.csv, the corresponding original edit.csv and a paired profile. It writes a new profile in Documents. Select this file on the next run to accumulate edits. Keep the old file for rollback. Changed timing or duplicate batches are rejected. Matching timestamps alone do not establish file identity.

## What changed

|Stage|Behaviour|
|---|---|
|1.2|Sample luminance changes at 5 Hz and audio energy at 20 Hz. Estimate style counts, context rate and nearby effect timing by speech and cut conditions with at least 12 examples. Lip opening is a reaction cue, never an emotion label.|
|1.3|Use five caption treatments with rule-based overrides for reactions, questions, answers, emphasis and cuts. With a profile, cycle PDF palettes by treatment ID in page order. Reorder the PDF to change the mapping.|
|1.4|Use adjacent lines, role, learned bracket preference and length guidance for situation proposals. The optional local language model requires the separate environment described in the Studio guide.|
|1.5|Index up to 128 short WAVs. Compare frequency centroid and duration, with a penalty for recently selected sounds. A frequency match may be a poor creative choice.|
|1.6|Check faces, text and detected animals. Salient regions influence placement. Check for missed subjects, including between samples.|
|1.7|Count changed style and sound choices by source phrase category. A strict majority with at least two votes wins. Only aggregate counts and a batch digest are retained in the feedback profile.|
|1.8|Record role, cut, speech condition, placement cues and selected sound in intent.json for local inspection.|
|1.9|Include review frames in ready.json after media and duration checks.|
|2.0|Assemble four tracks and navigate warnings in the current Premiere sequence.|

## 한국어 실무 순서

Learn.command에서 원본과 종편본을 비교한 뒤 Studio.command에서 생성한 profile.json을 선택합니다. 새 클린본에 기존 효과음이 포함됐는지 확인하고 대사와 현장음만 담긴 WAV를 넣으세요. 폰트와 보호 영역을 확인하고 상황 자막은 검토 후 채택합니다. 2.0 패널의 이전 경고와 다음 경고는 방금 조립한 시퀀스에서만 동작합니다. 자막은 투명 영상으로 조립되며 글자 교정은 웹 검수 화면에서 CSV로 저장한 뒤 다시 렌더합니다. 편집자가 확정한 변경만 Feedback.command로 학습합니다.

Work privately. Keep inputs, generated media, profiles, review files and sound banks out of source control. These outputs need editorial and loudness review before delivery.

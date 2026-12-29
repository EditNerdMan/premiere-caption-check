'use strict';

// Only consume the structured comparison. No source captions or file paths.
function renderReport(report,language,reviewOnly=false,stage=0,offset=0) {
  const t=(ko,en)=>language==='ko'?ko:en;
  const labels={
    unchanged:t('유지','Unchanged'),added:t('추가','Added'),removed:t('삭제','Removed'),
    text:t('문구','Text'),timing:t('시간','Timing'),both:t('문구와 시간','Text and timing'),
    split:t('분할','Split'),merge:t('병합','Merge'),resegment:t('재분할','Resegmented'),
    review:t('검토 구간','Review ranges')
  };
  const issues={
    internal_gap:t('중간 공백','Internal gap'),outer_timing:t('구간 경계 변화','Outer timing'),
    timeline_order_or_overlap:t('순서 또는 겹침','Order or overlap'),
    duplicate_timing:t('동일 시각 중복','Identical copies'),
    alignment_limit:t('비교 범위 초과','Alignment limit')
  };
  const reasons={
    internal_gap:t('자막 사이의 공백이 의도된 것인지 들어보세요.','Listen for a deliberate pause between cues.'),
    outer_timing:t('전체 이동을 감안해 양 끝 시각을 확인하세요.','Check both edges after the export shift.'),
    timeline_order_or_overlap:t('자막 겹침과 시작 순서를 확인하세요.','Check overlaps and the order of cue starts.'),
    duplicate_timing:t('동일 시각에 반복된 대사를 원음과 대조하세요.','Check identical copies against the audio.'),
    alignment_limit:t('기준 대사 주변을 짧게 나눠 다시 비교하세요.','Compare shorter sections around a known match.')
  };
  const names=[t('원본','Original'),t('중간본','Intermediate'),t('최종본','Final')];
  const original=stage ? names[stage-1] : names[0];
  const revision=stage ? names[stage] : t('수정본','Revision');
  const phase=stage?t(stage+'단계','Stage '+stage):'';
  const lines=[stage?phase+' · '+original+' → '+revision:t('Caption Diff · 자막 비교','Caption Diff · Caption comparison'),
    original+' '+report.before+' → '+revision+' '+report.after,
    Object.entries(labels).map(([key,label])=>label+' '+report.counts[key]).join(' · '),
    t('시각은 SRT 기준입니다. 자동 추정 결과를 원음과 대조하세요.',
      'Times follow the SRT files. Verify estimated matches against the audio.')];
  const delta=n=>(n>0?'+':'')+n+' ms';
  const range=r=>r.start+' → '+r.end;
  const sides=[['before',original],['after',revision]];
  for (const [reason,n] of Object.entries(report.reviewReasons)) lines.push(issues[reason]+' '+n);
  // A heavy recut can leave no ambiguous groups but many unmatched cues.
  // This is a manual spot-check prompt, not a change to matching or exit codes.
  const unmatched=report.counts.added+report.counts.removed;
  if (unmatched>=50 && 4*unmatched>=report.before+report.after) {
    lines.push(t('대규모 편집 가능성 · 추가·삭제가 많습니다. 검토 구간 수와 별개로 중간 수정본을 비교하고 처음·중간·끝을 원음과 대조하세요.',
      'Large edit possible · Many cues were added or removed. Even with no flagged ranges, compare intermediate versions and check the start, middle and end against the audio.'));
  }
  if (!report.changes) return lines.join('\n');
  lines.push('',reviewOnly?t('검토 대상만','Review only'):t('전체 변경','All changes'));
  if (!report.changes.length) lines.push(reviewOnly?t('검토 대상 없음','No ranges flagged'):t('변경 없음','No changes'));
  for (const [index,row] of report.changes.entries()) {
    lines.push('',(offset+index+1)+'. '+(stage?phase+' · ':'')+(row.reason?reasons[row.reason]:labels[row.type]));
    for (const [key,name] of sides) {
      const pos=row[key],end=row[key+'End'],time=row[key+'Time'];
      if (pos==null) continue;
      lines.push(name+' #'+pos+(end>pos?'–'+end:'')+' · '+range(time));
      for (const gap of time.gaps||[]) lines.push('  '+t('공백','Gap')+' #'+gap.afterCue+' → #'+(gap.afterCue+1)+' · '+range(gap)+' · '+gap.durationMs+' ms');
      const c=row[key+'Conflict'];
      if (c) lines.push('  #'+c.cues.join(' / #')+' · '+(c.kind==='order'?
        t('시작 순서 역전','Reversed starts')+' '+c.previousStart+' → '+c.currentStart:
        t('겹침','Overlap')+' '+range(c)+' · '+c.durationMs+' ms'));
    }
    for (const [i,pair] of (row.duplicates||[]).entries()) {
      lines.push(t('중복 묶음 ','Duplicate set ')+(i+1));
      for (const [key,name] of sides) {
        const copy=pair[key];
        lines.push('  '+name+' × '+copy.count+' · #'+copy.cues.join(', #')+' · '+range(copy));
      }
    }
    const timing=row.edges||row;
    if (timing.startMs!=null) lines.push(t('시작 / 종료 변화','Start / end change')+' '+delta(timing.startMs)+' / '+delta(timing.endMs));
    if (row.edges) {
      const e=row.edges;
      lines.push(t('전체 이동 추정','Estimated shift')+' '+delta(e.offsetMs),
        t('이동 제외 시작 / 종료','Residual start / end')+' '+delta(e.residualStartMs)+' / '+delta(e.residualEndMs),
        t('구간 길이 변화','Duration change')+' '+delta(e.durationChangeMs));
    }
  }
  return lines.join('\n');
}
function renderStages(stages,language,reviewOnly=false) {
  const intro=language==='ko'
    ? 'Caption Diff · 단계별 비교\n같은 자막이 두 단계에 모두 포함될 수 있습니다. 각 단계의 건수를 따로 확인하세요.'
    : 'Caption Diff · Compare versions\nA cue can change twice. Read each stage separately.';
  return [intro,renderReport(stages[0],language,reviewOnly,1),
    renderReport(stages[1],language,reviewOnly,2,stages[0].changes?.length ?? 0)].join('\n\n');
}
module.exports={renderReport,renderStages};

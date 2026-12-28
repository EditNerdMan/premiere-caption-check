'use strict';
const {diff}=require('./align.js');
const el=id=>document.getElementById(id);
const put=text=>{el('result').textContent=text;};
let page=0, en=false, original='', report=null, busy=false;
const t=(ko,eng)=>en?eng:ko;
let problem=null, reviewOnly=false, savedPage=0;
function rows() {
  return reviewOnly ? report.changes.filter(row=>row.type==='review') : report.changes;
}
function resetView() {
  page=0;
  savedPage=0;
  reviewOnly=false;
}
function render() {
  el('review').disabled=!(report && report.counts.review);
  el('review').textContent=reviewOnly?'전체 변경 · All changes':'검토 구간만 · Review only';
  if(problem) {
    const side=problem.second?t('수정본','Revision'):t('원본','Original');
    const detail={
      read:t('파일을 읽을 수 없습니다.','Cannot read file.'),
      empty:t('파일이 비어 있습니다.','File is empty.'),
      size:t('자막 1만 개 또는 200만 자를 초과했습니다.','Limit: 10,000 cues or 2M UTF-16 units.'),
      format:t('UTF-8 SRT 형식과 시간을 확인하세요.','Check UTF-8 and cue timings.')
    }[problem.code];
    const retry=problem.second?t('원본은 유지됩니다. 수정본을 다시 선택하세요.','Original kept. Reselect the revision.'):
      t('원본을 다시 선택하세요.','Reselect the original.');
    return put(side+' · '+detail+'\n'+retry);
  }
  if(!report) return put(original?t('원본 준비 완료. 수정본을 선택하세요.','Select a revision.'):t('원본 SRT를 선택하세요.','Select an original SRT.'));
  const labels=t(['유지','추가','삭제','문구','시간','문구와 시간','검토 구간'],['Same','Added','Removed','Text','Timing','Both','Review ranges']);
  const names=['unchanged','added','removed','text','timing','both','review'];
  const signed=v=>(v>0?'+':'')+v;
  const visible=rows();
  const pages=Math.max(1,Math.ceil(visible.length/3));
  const c=report.counts;
  const lines=[report.before+' → '+report.after+'   ·   '+(page+1)+' / '+pages,
    t('유지 ','Same ')+c.unchanged+t('  추가 ','  Add ')+c.added+t('  삭제 ','  Remove ')+c.removed,
    t('문구 ','Text ')+c.text+t('  시간 ','  Timing ')+c.timing+t('  둘 다 ','  Both ')+c.both,
    t('순번 · 시작 / 종료 변화(ms)','Cue · start / end change (ms)')];
  if(c.review)lines.push((reviewOnly?t('검토 구간만 ','Review only '):t('검토 구간 ','Review ranges '))+c.review);
  for(const r of visible.slice(page*3,page*3+3)) {
    const range=(v,end)=>v?'#'+v+(end && end!==v?'–'+end:''):'—';
    lines.push(labels[names.indexOf(r.type)]+'  '+range(r.before,r.beforeEnd)+' → '+range(r.after,r.afterEnd)+
      (r.startMs===undefined?'':'   '+signed(r.startMs)+' / '+signed(r.endMs)));
  }
  lines.push(t('자동 추정입니다. 실제 대사와 대조하세요.','Estimated matches. Check dialogue.'));
  put(lines.join('\n'));
}
async function pick(second) {
  if(busy)return;
  if(second&&!original)return render();
  busy=true;
  let code='read';
  try {
    const f=await require('uxp').storage.localFileSystem.getFileForOpening({types:['srt']});
    if(!f)return;
    const s=await f.read();
    if(typeof s!=='string')throw Error();
    if(s.length>2000000){code='size';throw Error();}
    if(!s.trim()){code='empty';throw Error();}
    code='format';
    resetView();
    if(second) report=diff(original,s);
    else {diff(s,s);original=s;report=null;}
    problem=null;
    render();
  } catch (error) {
    if(code==='format' && error && error.message==='1–10,000')code='size';
    resetView();
    problem={second,code};
    if(!second)original='';
    report=null;
    render();
  } finally {busy=false;}
}
el('before').onclick=()=>pick(false);
el('after').onclick=()=>pick(true);
el('example').onclick=()=>{
  if(busy)return;
  resetView();
  problem=null;
  original=__ORIGINAL_SRT__;
  report=diff(original,__REVISION_SRT__);
  render();
};
el('clear').onclick=()=>{if(!busy){resetView();problem=null;original='';report=null;render();}};
el('language').onclick=()=>{en=!en;el('language').textContent=en?'한국어':'English';render();};

el('review').onclick=()=>{
  if(busy || !report || !report.counts.review)return;
  if(reviewOnly) page=savedPage;
  else {savedPage=page;page=0;}
  reviewOnly=!reviewOnly;
  render();
};
el('prev').onclick=()=>{if(report&&page>0){page--;render();}};
el('next').onclick=()=>{if(report&&(page+1)*3<rows().length){page++;render();}};

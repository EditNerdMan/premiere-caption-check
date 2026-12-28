'use strict';
const {diff}=require('./diff.js');
const el=id=>document.getElementById(id);
const put=text=>{el('result').textContent=text;};
let page=0, en=false, original='', report=null, busy=false;
const t=(ko,eng)=>en?eng:ko;
function render() {
  if(!report) return put(original?t('원본 준비 완료. 수정본을 선택하세요.','Select a revision.'):t('원본 SRT를 선택하세요.','Select an original SRT.'));
  const labels=t(['유지','추가','삭제','문구','시간','문구와 시간','검토 구간'],['Same','Added','Removed','Text','Timing','Both','Review ranges']);
  const names=['unchanged','added','removed','text','timing','both','review'];
  const signed=v=>(v>0?'+':'')+v;
  const pages=Math.max(1,Math.ceil(report.changes.length/3));
  const c=report.counts;
  const lines=[report.before+' → '+report.after+'   ·   '+(page+1)+' / '+pages,
    t('유지 ','Same ')+c.unchanged+t('  추가 ','  Add ')+c.added+t('  삭제 ','  Remove ')+c.removed,
    t('문구 ','Text ')+c.text+t('  시간 ','  Timing ')+c.timing+t('  둘 다 ','  Both ')+c.both,
    t('순번 · 시작 / 종료 변화(ms)','Cue · start / end change (ms)')];
  if(c.review)lines.push(t('검토 구간 ','Review ranges ')+c.review);
  for(const r of report.changes.slice(page*3,page*3+3)) {
    const range=(v,end)=>v?'#'+v+(end?'–'+end:''):'—';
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
  try {
    const f=await require('uxp').storage.localFileSystem.getFileForOpening({types:['srt']});
    if(!f)return;
    const s=await f.read();
    page=0;
    if(second) report=diff(original,s);
    else {diff(s,s);original=s;report=null;}
    render();
  } catch {
    if(!second)original='';
    report=null;
    put(t('UTF-8 SRT 형식과 시간을 확인하세요.','Check UTF-8 and cue timings.'));
  } finally {busy=false;}
}
el('before').onclick=()=>pick(false);
el('after').onclick=()=>pick(true);
el('example').onclick=()=>{
  if(busy)return;
  page=0;
  original='1\n00:00:01,000 --> 00:00:03,000\nDaybreak\n\n2\n00:00:02,800 --> 00:00:03,300\nFirst light\n\n3\n00:00:04,000 --> 00:00:06,000\nMorning arrives';
  report=diff(original,original.replace('02,800','03,000').replace('03,300','04,000'));
  render();
};
el('clear').onclick=()=>{if(!busy){original='';report=null;render();}};
el('language').onclick=()=>{en=!en;el('language').textContent=en?'한국어':'English';render();};

el('prev').onclick=()=>{if(report&&page>0){page--;render();}};
el('next').onclick=()=>{if(report&&(page+1)*3<report.changes.length){page++;render();}};

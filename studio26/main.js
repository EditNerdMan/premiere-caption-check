'use strict';
const ux=require('uxp'),pp=require('premierepro');
const version=String(ux.host.version);
const api=require('./host.js').host(pp,version);
const {prepare,preview,build,writePair,match}=require('./repair.js');
const {target}=require('./host.js');
const {pack,restore,scan}=require('./queue.js');
const {parse,openRows}=require('./queue.js');
const el=id=>document.getElementById(id),fs=ux.storage.localFileSystem;
const {modes,context,dictionary,speech,summary,textEdits,batch}=require('./speech.js');
const {learnAI,aiPlan,auditMeaning}=require('./semantic.js');
let signals=[],signalIndex=0;
let model=null;
const {dialoguePlan,readStyle,saveStyle,trainPatterns,patternPlan,learnTerms,referencePlan,presets,profile,audit,saveReports}=require('./delivery.js');
let mode=modes[0];
let refText=null;
let qcText='',qcName='',qc=null,policy=presets[0],cursor=-1,undo=null;
let input='',plan=null,terms=[];
const reasons={pattern:'패턴',ko:'표기',term:'사전',fast:'빠름',wrap:'줄바꿈',long:'장문',repeat:'반복',protected:'보호'};
function reason(item){
  if(!item||!item.flags)return '';
  return ' · '+item.cps+' cps '+item.flags.map(k=>en?k:reasons[k]).join(' ');
}
function loadText(text){rows=parse(text);input=text;plan=null;i=0;}
let en=false,busy=false,link=null,rows=[],i=0,armed=null;
const t=(ko,eng)=>en?eng:ko;
const say=s=>{el('status').textContent=s;};
const states={approved:['승인','Approved'],fix:['수정 필요','Needs changes'],hold:['보류','On hold'],pending:['미검토','Pending'],reviewed:['검토 완료','Reviewed']};
function render(){
  el('mode').textContent=({keep:t('줄 유지','Keep lines'),talk:t('대화형','Dialogue'),wrap:t('길이 기준','Length')})[mode];
  el('context').disabled=!plan||!plan.mode;
  el('learn').disabled=!refText;
  el('ai').textContent=t('AI 교정','AI review');
  el('ai').disabled=!input||!model||!model.ai||!model.ai.size;
  el('meaning').textContent=t('의미 변화 › ','Meaning › ')+signals.length;
  el('meaning').disabled=!refText;
  el('dialogue').textContent=t('문맥 교정','Dialogue QC');
  el('saveStyle').textContent=t('성향 저장','Save style');
  el('readStyle').textContent=t('성향 열기','Load style');
  el('dialogue').disabled=!model||!input;
  el('saveStyle').disabled=!model||!model.counts.length;
  el('train').disabled=!refText;
  el('predict').disabled=!model||!input;
  el('forget').disabled=!model;
  el('train').textContent=model?t('다시 학습','Retrain'):t('패턴 학습','Learn');
  el('predict').textContent=t('패턴 검토','Patterns')+(model?' '+model.rules.length:'');
  el('forget').textContent=t('학습 지우기','Clear rules');
  el('transfer').disabled=!qc||!qc.stats||!qc.stats.differences;
  el('preset').textContent=policy.name;
  el('undoAll').disabled=!undo||undo.plan!==plan;
  el('selectAll').disabled=!plan||!!plan.patterns;
  el('quality').textContent=qc?qualityLabel():t('납품 SRT 선택 · 편집 목록과 별도','Choose a QC file · independent of edit list');
  el('confirm').disabled=!armed;
  el('host').textContent='Premiere '+version+(link?' · '+link.s.name+'\nV '+link.video+' · A '+link.audio+' · CC '+link.captions+' · '+(254016000000/link.tb).toFixed(3)+' fps · +'+(link.zero/254016000000).toFixed(3)+' s':t(' · 연결을 누르세요',' · Connect first'));
  const r=rows[i];
  el('item').textContent=r?(i+1)+' / '+rows.length+' · '+states[r.state][+en]+' · '+(r.ms/1000).toFixed(3)+' s'+reason(plan&&plan.items[i])+'\n'+(plan?preview(plan,i):r.label):
    t('SRT 또는 웹 보고서 TXT를 여세요.','Open an SRT or web report TXT.');
  const item=plan&&plan.items[i];
  if(item&&item.pattern){
    const p=item.pattern;
    if(p.kind==='knn')el('item').textContent+='\n'+t('유사 사례 중 생략 ','Nearby cuts ')+p.n+'/'+p.total+t(' · 원음 확인',' · Listen');
    else if(p.kind==='context')el('item').textContent+='\n'+t('원음 확인 ','Listen ')+p.gap+' ms · '+p.n+'/'+p.total;
    else el('item').textContent+='\n'+p.n+'/'+p.total+' · '+(p.safe?t('개별 선택','Pick one'):t('검토만','Check only'))+' · '+p.from+' → '+(p.to||t('삭제','omit'));
  }
  el('pick').disabled=!item||!item.changed;
  el('pick').textContent=item&&item.selected?t('선택 해제','Unpick'):t('선택','Pick');
  for(const [id,label] of Object.entries({learn:'Term draft',context:'Context',transfer:'Use diff',qc:'QC SRT',custom:'Rules JSON',ref:'Reference',issue:'Flag ›',selectAll:'Pick all edits',undoAll:'Restore picks',speech:'Korean',terms:'Terms',reviewNext:'Flag ›',batch:'Batch',auto:'Suggest',compare:'Compare SRT',exportPair:'Save SRT',match:'Check CC',stage:'Bin + marks',store:'Save review',resume:'Resume',scan:'Check range',lang:'한국어',prev:'‹ Prev',next:'Next ›',home:'Return',approve:'Approve',fix:'Fix',hold:'Hold',pending:'Pending',copy:'Copy + markers',bring:'Import SRT'})){
    el(id).textContent=en?label:({learn:'사전 후보',context:'앞뒤 대사',transfer:'차이 검토',qc:'납품 SRT',custom:'기준 JSON',ref:'기준본 대조',issue:'경고 ›',selectAll:'제안 전체 선택',undoAll:'선택 복원',speech:'말자막',terms:'사전',reviewNext:'후보 ›',batch:'일괄 검사',auto:'자동 제안',compare:'수정본 비교',exportPair:'SRT 저장',match:'배치 대조',stage:'빈 + 마커',store:'검토 저장',resume:'검토 복원',scan:'범위 검사',lang:'English',prev:'‹ 이전',next:'다음 ›',home:'복귀',approve:'승인',fix:'수정',hold:'보류',pending:'미검토',copy:'복제 + 마커',bring:'SRT 가져오기'})[id];
  }
}
function bind(id,fn){
  el(id).onclick=async()=>{
    if(busy)return;
    busy=true;
    const action=armed;
    armed=null;
    el('confirm').disabled=true;
    say('');
    try{
      if(!/^26\./.test(version))throw Error('version');
      await fn(action);
    }catch(e){
      const code=String(e.message);
      if(['changed','project','sequence'].includes(code))link=null;
      const hint={
        style:t('문맥 성향 JSON을 확인하세요','Check context profile JSON'),
        profile:t('기준 JSON 형식을 확인하세요','Check rules JSON'),
        qc:t('납품 SRT를 먼저 여세요','Choose QC SRT first'),
        dictionary:t('사전은 한 줄에 보호어 또는 원문 탭 교정어','One term or source, tab, correction per line'),
        batch:t('1–100개 파일을 선택하세요','Select 1–100 files'),
        changes:t('수정안 1–250건 선택','Pick 1–250 changes'),
        timing:t('겹침·길이·범위 확인','Check overlap, duration and range'),
        pair:t('자막 수와 시작 시간이 같아야 합니다','Match cue count and starts'),
        unreadable:t('캡션 확인 불가 · SRT 저장만 사용','Cannot read captions · use Save SRT'),
        conflict:t('기존 캡션과 겹침 · SRT 저장만 사용','Caption overlap · use Save SRT'),
        mismatch:t('저장한 프로젝트·시퀀스·입력 파일을 확인하세요.','Check project, sequence and original input.'),
        version:t('26.x 전용','26.x only'),outside:t('시퀀스 범위 밖','Outside sequence'),
        duplicate:t('같은 이름이 이미 있습니다.','Name already in root bin.'),
        format:t('SRT 또는 웹 TXT 형식을 확인하세요.','Check SRT or web TXT format.'),
        empty:t('비어 있는 시퀀스입니다.','Sequence is empty.')
      }[code];
      say(hint||(id==='confirm'?t('실행 결과 미확정. 재시도 전 빈과 복제본 확인','Unverified. Inspect bin and copies before retrying.'):
        t('활성 시퀀스·입력 확인 후 다시 연결하세요.','Check sequence and input, then reconnect.')));
    }finally{busy=false;render();}
  };
}
function qualityLabel(){
  let line=qcName+' · '+qc.risk+' · '+qc.score+'% · '+qc.rows.length+
    '\nSTOP '+qc.stop+' · REVIEW '+qc.review;
  if(qc.stats){
    const s=qc.stats;
    line+='\n'+t('짝 ','Pairs ')+s.paired+'/'+s.source+t(' · 기준 ',' · Ref ')+s.reference+
      t(' · 차이 ',' · Diffs ')+s.differences+t(' · 교정 일치 ',' · Fixed ')+s.correct;
    line+='\n'+t('불필요 제안 ','Extra edits ')+s.falseAlarm+t(' · 누락 ',' · Miss ')+s.miss+t(' · 불일치 ',' · Wrong ')+s.wrong;
    if(!s.paired)line+=t(' · 대조 불가',' · No match');
  }
  return line;
}
function setPolicy(p){
  policy=p;cursor=-1;refText=null;signals=[];signalIndex=0;
  if(qc)qc=audit(qcText,policy,null,terms,mode);
}
bind('preset',()=>setPolicy(presets[(presets.indexOf(policy)+1)%presets.length]));
bind('custom',async()=>{
  const f=await fs.getFileForOpening({types:['json']});
  if(f){
    try{setPolicy(profile(JSON.parse(await f.read())));}catch(e){throw Error('profile');}
  }
});
bind('qc',async()=>{
  const f=await fs.getFileForOpening({types:['srt']});
  if(!f)return;
  const text=await f.read(),result=audit(text,policy,null,terms,mode);
  signals=[];signalIndex=0;refText=null;qc=result;qcName=f.name;qcText=text;cursor=-1;
});
bind('ref',async()=>{
  if(!qc)throw Error('qc');
  const f=await fs.getFileForOpening({types:['srt']});
  if(!f)return;
  const ref=await f.read();
  const changes=auditMeaning(qcText,ref);
  qc=audit(qcText,policy,ref,terms,mode);signals=changes;signalIndex=0;refText=ref;cursor=-1;
  say(t('동일 시간만 대조 · 보고서에서 제외 건수 확인','Exact intervals only · check unmatched counts'));
});
bind('meaning',()=>{
  if(!signals.length)return say(t('표시할 변화 없음 · 원음 확인 필요','No flags · verify audio'));
  const r=signals[signalIndex];
  signalIndex=(signalIndex+1)%signals.length;
  const labels={number:'수치',negation:'부정',question:'질문',intent:'의도',identity:'명칭',speaker:'화자',short:'축약'};
  say('QC #'+(r.i+1)+' · '+r.flags.map(k=>en?k:labels[k]).join(' ')+'\n'+r.a+' → '+r.b);
});
bind('transfer',()=>{
  if(!qc||!qc.stats||!qc.stats.differences)return;
  armed={transfer:true};
  say(t('실행 시 편집 목록 교체 · 선택은 별도','Confirm replaces edit list · picks separate'));
});
bind('issue',()=>{
  if(!qc)throw Error('qc');
  for(let n=1;n<=qc.rows.length;n++){
    const j=(cursor+n)%qc.rows.length,r=qc.rows[j];
    if(r.flags.length||(r.outcome&&r.outcome!=='same')){
      cursor=j;say('QC #'+r.n+' · '+(r.start===undefined?'?':r.start+' ms')+' · '+r.flags.join(', ')+' '+r.outcome);return;
    }
  }
  say(t('검출된 경고 없음','No flags'));
});
bind('reports',async()=>{
  if(!qc)throw Error('qc');
  const folder=await fs.getFolder();
  if(!folder)return;
  await saveReports(qc,folder,Date.now());
  say(t('보고서 저장 완료 · 문구 제외','Reports saved · no dialogue'));
});
bind('selectAll',()=>{
  if(!plan||plan.patterns)return;
  if(!undo||undo.plan!==plan)undo={plan,picks:plan.items.map(x=>x.selected)};
  for(const item of plan.items)if(!item.pattern)item.selected=item.changed;
  say(t('선택 ','Picked ')+plan.items.filter(x=>x.selected).length);
});
bind('undoAll',()=>{
  if(!undo||undo.plan!==plan)return;
  plan.items.forEach((x,n)=>x.selected=undo.picks[n]);undo=null;
  say(t('선택 복원 완료','Picks restored'));
});
bind('connect',async()=>{link=null;link=await api.bind();say(t('연결됨 · 재생 위치 저장','Connected · position stored'));});
bind('demo',()=>{loadText('1\n00:00:01,000 --> 00:00:03,000\nHello\n\n2\n00:00:02,800 --> 00:00:03,300\nWorld');i=0;});
bind('lang',()=>{en=!en;});
bind('load',async()=>{
  const f=await fs.getFileForOpening({types:['srt','txt']});
  if(!f)return;
  loadText(await f.read());
});
bind('scan',async()=>{
  await api.check(link);
  if(!rows.length)throw Error('format');
  const bad=scan(rows,link,target);
  if(bad.length)i=bad[0];
  say(t('범위 밖 ','Outside ')+bad.length+' / '+rows.length+(bad.length?' · #'+(i+1):''));
});
bind('store',async()=>{
  await api.check(link);
  const data=pack(link,rows,i);
  const f=await fs.getFileForSaving('caption-review.json',{types:['json']});
  if(!f)return;
  await api.check(link);
  await f.write(data);
  say(t('검토 저장 완료','Review saved'));
});
bind('resume',async()=>{
  await api.check(link);
  const f=await fs.getFileForOpening({types:['json']});
  if(!f)return;
  const data=await f.read();
  await api.check(link);
  const saved=restore(data,link,rows);
  rows=saved.rows;i=saved.i;
  say(t('검토 복원 완료 · ','Resumed · ')+rows.length);
});
bind('save',async()=>{
  if(!rows.length)throw Error('format');
  const f=await fs.getFileForSaving('caption-studio.tsv',{types:['tsv']});
  if(f)await f.write(['entry\tsrt_ms\tdecision',...rows.map((r,n)=>[n+1,r.ms,r.state].join('\t'))].join('\n')+'\n');
});
for(const [id,state] of Object.entries({approve:'approved',fix:'fix',pending:'pending',hold:'hold'}))
  bind(id,()=>{if(rows[i])rows[i].state=state;});
for(const [id,delta] of [['prev',-1],['next',1]])bind(id,()=>{if(rows.length)i=(i+delta+rows.length)%rows.length;});
for(const id of ['jump','home'])bind(id,async()=>{
  if(id==='jump'&&!rows.length)throw Error('format');
  say('Frame '+await api.jump(link,id==='home'?null:rows[i].ms));
});
bind('copy',async()=>{
  await api.check(link);
  const list=openRows(rows);
  if(!list.length||list.length>250)return say(t('미해결 1–250건만 지원','Requires 1–250 open entries'));
  const bad=scan(list,link,target);
  if(bad.length){i=rows.indexOf(list[bad[0]]);throw Error('outside');}
  armed={list};
  say(t('시퀀스 복제 후 마커 추가 · ','Copy sequence and mark · ')+list.length+' · '+link.s.name);
});
bind('bring',async()=>{
  await api.check(link);
  const file=await fs.getFileForOpening({types:['srt']});
  if(!file)return;
  if(!/\.srt$/i.test(file.name))throw Error('format');
  const text=await file.read();
  if(/^\s*Caption (Review|Translate QC)/.test(text))throw Error('format');
  parse(text);
  armed={file};
  say(t('프로젝트 루트에 추가 · ','Import to root bin · ')+file.name);
});
function report(s){
  return t('전체 ','Cues ')+s.cues+t(' · 제안 ',' · Edits ')+s.changes+
    t(' · 표기 ',' · KO ')+(s.ko||0)+t(' · 사전 ',' · Terms ')+(s.term||0)+
    t(' · 줄바꿈 ',' · Wrap ')+(s.wrap||0)+t(' · 빠름 ',' · Fast ')+(s.fast||0)+
    t(' · 장문 ',' · Long ')+(s.long||0)+t(' · 반복 ',' · Repeat ')+(s.repeat||0);
}
bind('mode',()=>{
  if(plan&&plan.items.some(x=>x.selected)){
    armed={switchMode:true};
    return say(t('실행 시 제안 선택 초기화','Confirm to reset picks and switch'));
  }
  switchMode();
});
function switchMode(){
  mode=modes[(modes.indexOf(mode)+1)%modes.length];
  if(plan&&plan.mode)plan=plan.ai?aiPlan(input,model.ai,terms,mode):plan.dialogue?dialoguePlan(input,model,terms,mode):plan.patterns?patternPlan(input,model,terms,mode):speech(input,terms,mode);
  if(qc)qc=audit(qcText,policy,refText,terms,mode);
  undo=null;cursor=-1;
  say(t('분절 기준 변경 · 시간 유지','Line policy changed · times preserved'));
}
bind('context',()=>{
  if(!plan||!plan.mode)return;
  const [before,after]=context(plan,i);
  say(t('앞 ','Prev ')+(before||'—')+'\n'+t('뒤 ','Next ')+(after||'—'));
});
bind('train',()=>{
  if(!refText)throw Error('qc');
  if(plan&&plan.patterns)return say(t('먼저 학습 지우기','Clear rules first'));
  const next=trainPatterns([[qcText,refText]]);
  next.ai=learnAI([[qcText,refText]]);
  const s=next.stats;
  model=next.ai.size||next.rules.length||next.counts.length?next:null;
  say(t('대조 ','Pairs ')+s.paired+t(' · 삭제/추가/교체/공백 ',' · Cut/add/swap/space ')+
    [s.cut,s.insert,s.replace,s.space].join('/')+t(' · 세션 규칙 ',' · Session rules ')+next.rules.length+t(' · 문맥 통계 ',' · Edge counts ')+next.counts.length);
});
bind('forget',()=>{
  model=null;
  if(undo&&undo.plan.patterns)undo=null;
  if(plan&&plan.patterns)plan=null;
  say(t('패턴 및 패턴 선택 삭제','Rules and pattern picks cleared'));
});
bind('saveStyle',async()=>{
  if(!model||!model.counts.length)throw Error('style');
  const style=saveStyle(model),folder=await fs.getFolder();
  if(!folder)return;
  armed={style,folder};
  say(t('응답어 통계만 저장 · 실행 ','Save edge counts only · Confirm ')+folder.name);
});
bind('readStyle',async()=>{
  if(plan&&plan.patterns)return say(t('먼저 학습 지우기','Clear rules first'));
  const f=await fs.getFileForOpening({types:['json']});
  if(!f)return;
  model=readStyle(await f.read());
  say(t('성향 교체 · 통계 ','Style replaced · counts ')+model.counts.length);
});
for(const key of ['predict','dialogue','ai'])bind(key,()=>{
  if(!model)throw Error('qc');
  if(plan&&plan.items.some(x=>x.selected))return say(t('기존 선택을 먼저 저장하고 SRT를 다시 여세요','Save picks and reopen SRT first'));
  if(key==='ai'&&!model.ai)return say(t('초안과 기준본을 다시 학습하세요','Train with two SRT files'));
  plan=key==='ai'?aiPlan(input,model.ai,terms,mode):key==='dialogue'?dialoguePlan(input,model,terms,mode):patternPlan(input,model,terms,mode);
  undo=null;
  i=Math.max(0,plan.items.findIndex(x=>x.pattern));
  const found=plan.items.filter(x=>x.pattern);
  say(t('패턴 일치 ','Matches ')+found.length+t(' · 개별 선택 가능 ',' · Pickable ')+found.filter(x=>x.changed).length+
    t(' · 나머지 검토만',' · Others review only'));
});
bind('learn',async()=>{
  if(!refText)throw Error('qc');
  const pairs=learnTerms(qcText,refText);
  if(!pairs.length)return say(t('반복된 단일 표기 변경 없음','No recurring term pairs'));
  const folder=await fs.getFolder();
  if(!folder)return;
  armed={folder,pairs};
  say(t('개인 단어 포함 · TSV 저장 ','Private terms · save TSV ')+pairs.length+' · '+folder.name);
});
bind('terms',async()=>{
  const f=await fs.getFileForOpening({types:['txt','tsv']});
  if(!f)return;
  terms=dictionary(await f.read());
  if(qc)setPolicy(policy);
  plan=null;
  say(t('사전 적용 · 말자막을 누르세요 ','Terms loaded · press Korean ')+terms.length);
});
bind('speech',()=>{
  plan=speech(input,terms,mode);
  i=Math.max(0,plan.items.findIndex(x=>x.changed));
  say(report(summary(plan)));
});
bind('reviewNext',()=>{
  if(!plan)throw Error('format');
  for(let n=1;n<=plan.items.length;n++){
    const j=(i+n)%plan.items.length,r=plan.items[j];
    if(plan.patterns?!!r.pattern:(r.changed||(r.flags&&r.flags.some(f=>f!=='protected')))){i=j;return;}
  }
  say(t('후보 없음','None flagged'));
});
bind('batch',async()=>{
  const files=await fs.getFileForOpening({types:['srt'],allowMultiple:true});
  if(!files||!files.length)return;
  say(t('검사 중','Scanning'));
  const result=await batch(files,terms,mode);
  say(t('파일 ','Files ')+result.files+t(' · 실패 ',' · Failed ')+result.failed+'\n'+report(result));
});
for(const id of ['auto','compare'])bind(id,async()=>{
  let revision;
  if(id==='compare'){
    const f=await fs.getFileForOpening({types:['srt']});
    if(!f)return;
    revision=await f.read();
  }
  plan=prepare(input,revision);
  i=Math.max(0,plan.items.findIndex(x=>x.changed));
  say(t('제안 ','Proposed ')+plan.items.filter(x=>x.changed).length);
});
bind('pick',()=>{
  if(!plan||!plan.items[i].changed)return;
  const item=plan.items[i];
  item.selected=!item.selected;
  say(t('선택 ','Picked ')+plan.items.filter(x=>x.selected).length);
});
bind('match',async()=>{
  const result=match(plan||prepare(input),link,await api.captionRanges(link));
  if(result.first>=0)i=result.first;
  say((result.track===null?t('캡션 없음','No captions'):'CC '+(result.track+1))+
    t(' · 시간 일치 ',' · Timings ')+result.hits+'/'+rows.length+
    t(' · 추가 ',' · Extra ')+result.extra);
});
async function preflight(stage){
  if(!stage&&plan&&plan.speech)return textEdits(plan);
  await api.check(link);
  if(!plan)throw Error('changes');
  const out=build(plan,link,stage?await api.captionRanges(link):[]);
  if(out.conflicts.length){i=out.conflicts[0];throw Error('conflict');}
  return out;
}
for(const id of ['exportPair','stage'])bind(id,async()=>{
  const stage=id==='stage',out=await preflight(stage);
  const folder=await fs.getFolder();
  if(!folder)return;
  armed={folder,stage};
  say(t('백업 + 수정본 ','Backup + edits ')+out.chosen.length+
    (stage?t(' · 빈 가져오기 + 복제 마커',' · import + copy markers'):'')+' · '+folder.name);
});
bind('confirm',async action=>{
  if(!action)return;
  if(action.switchMode)return switchMode();
  if(action.style){
    const file=await action.folder.createFile('Context-'+Date.now()+'.json',{overwrite:false});
    await file.write(action.style);
    if(await file.read()!==action.style)throw Error('verify');
    return say(t('성향 저장 완료','Style saved'));
  }
  if(action.pairs){
    const f=await action.folder.createFile('Terms-'+Date.now()+'.tsv',{overwrite:false});
    const value=action.pairs.map(pair=>pair.join('\t')).join('\n')+'\n';
    await f.write(value);
    if(await f.read()!==value)throw Error('verify');
    return say(t('후보 저장 · 검토 후 사전에서 열기','Saved · review before loading Terms'));
  }
  if(action.transfer){
    const proposed=referencePlan(qcText,refText);
    loadText(qcText);plan=proposed;i=plan.items.findIndex(x=>x.changed);
    say(t('기준본 차이 · 선택 후 저장 ','Reference edits · pick before saving ')+qc.stats.differences);
    return;
  }
  if(action.folder){
    const out=await preflight(action.stage);
    const edited=await writePair(action.folder,plan,out,Date.now());
    if(!action.stage)return say(t('백업·수정본 저장 완료','Backup and edits saved'));
    await preflight(true);
    await api.bring(link,edited);
    await preflight(true);
    const result=await api.markCopy(link,out.chosen);
    say(t('빈 + 복제 마커 완료 · 캡션 배치는 수동 ','Imported + marked copy · place SRT manually ')+result.count);
    return;
  }
  if(action.file){await api.bring(link,action.file);say(t('가져오기 확인 · 빈','Verified · root bin'));}
  else{
    const result=await api.markCopy(link,action.list);
    say(t('복제본 확인 · ','Verified copy · ')+result.copy.name+' · '+result.count);
  }
});
bind('cancel',()=>say(t('실행 취소','Disarmed')));
render();

'use strict';
const ux=require('uxp'),pp=require('premierepro');
const version=String(ux.host.version);
const api=require('./host.js').host(pp,version);
const {prepare,preview,build,writePair,match}=require('./repair.js');
const {target}=require('./host.js');
const {pack,restore,scan}=require('./queue.js');
const {parse,openRows}=require('./queue.js');
const el=id=>document.getElementById(id),fs=ux.storage.localFileSystem;
const {dictionary,speech,summary,textEdits,batch}=require('./speech.js');
let input='',plan=null,terms=[];
const reasons={ko:'표기',term:'사전',fast:'빠름',wrap:'줄바꿈',long:'장문',repeat:'반복',protected:'보호'};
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
  el('confirm').disabled=!armed;
  el('host').textContent='Premiere '+version+(link?' · '+link.s.name+'\nV '+link.video+' · A '+link.audio+' · CC '+link.captions+' · '+(254016000000/link.tb).toFixed(3)+' fps · +'+(link.zero/254016000000).toFixed(3)+' s':t(' · 연결을 누르세요',' · Connect first'));
  const r=rows[i];
  el('item').textContent=r?(i+1)+' / '+rows.length+' · '+states[r.state][+en]+' · '+(r.ms/1000).toFixed(3)+' s'+reason(plan&&plan.items[i])+'\n'+(plan?preview(plan,i):r.label):
    t('SRT 또는 웹 보고서 TXT를 여세요.','Open an SRT or web report TXT.');
  const item=plan&&plan.items[i];
  el('pick').disabled=!item||!item.changed;
  el('pick').textContent=item&&item.selected?t('선택 해제','Unpick'):t('선택','Pick');
  for(const [id,label] of Object.entries({speech:'Korean',terms:'Terms',reviewNext:'Flag ›',batch:'Batch',auto:'Suggest',compare:'Compare SRT',exportPair:'Save SRT',match:'Check CC',stage:'Bin + marks',store:'Save review',resume:'Resume',scan:'Check range',lang:'한국어',prev:'‹ Prev',next:'Next ›',home:'Return',approve:'Approve',fix:'Fix',hold:'Hold',pending:'Pending',copy:'Copy + markers',bring:'Import SRT'})){
    el(id).textContent=en?label:({speech:'말자막',terms:'사전',reviewNext:'후보 ›',batch:'일괄 검사',auto:'자동 제안',compare:'수정본 비교',exportPair:'SRT 저장',match:'배치 대조',stage:'빈 + 마커',store:'검토 저장',resume:'검토 복원',scan:'범위 검사',lang:'English',prev:'‹ 이전',next:'다음 ›',home:'복귀',approve:'승인',fix:'수정',hold:'보류',pending:'미검토',copy:'복제 + 마커',bring:'SRT 가져오기'})[id];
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
bind('terms',async()=>{
  const f=await fs.getFileForOpening({types:['txt','tsv']});
  if(!f)return;
  terms=dictionary(await f.read());
  plan=null;
  say(t('사전 적용 · 말자막을 누르세요 ','Terms loaded · press Korean ')+terms.length);
});
bind('speech',()=>{
  plan=speech(input,terms);
  i=Math.max(0,plan.items.findIndex(x=>x.changed));
  say(report(summary(plan)));
});
bind('reviewNext',()=>{
  if(!plan)throw Error('format');
  for(let n=1;n<=plan.items.length;n++){
    const j=(i+n)%plan.items.length,r=plan.items[j];
    if(r.changed||(r.flags&&r.flags.some(f=>f!=='protected'))){i=j;return;}
  }
  say(t('후보 없음','None flagged'));
});
bind('batch',async()=>{
  const files=await fs.getFileForOpening({types:['srt'],allowMultiple:true});
  if(!files||!files.length)return;
  say(t('검사 중','Scanning'));
  const result=await batch(files,terms);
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

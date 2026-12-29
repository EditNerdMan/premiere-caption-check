'use strict';
const ux=require('uxp'),pp=require('premierepro');
const version=String(ux.host.version);
const api=require('./host.js').host(pp,version);
const {parse,openRows}=require('./queue.js');
const el=id=>document.getElementById(id),fs=ux.storage.localFileSystem;
let en=false,busy=false,link=null,rows=[],i=0,armed=null;
const t=(ko,eng)=>en?eng:ko;
const say=s=>{el('status').textContent=s;};
const states={approved:['승인','Approved'],fix:['수정 필요','Needs changes'],hold:['보류','On hold'],pending:['미검토','Pending'],reviewed:['검토 완료','Reviewed']};
function render(){
  el('confirm').disabled=!armed;
  el('host').textContent='Premiere '+version+(link?' · '+link.s.name+'\nV '+link.video+' · A '+link.audio+' · CC '+link.captions+' · '+(254016000000/link.tb).toFixed(3)+' fps':t(' · 연결을 누르세요',' · Connect first'));
  const r=rows[i];
  el('item').textContent=r?(i+1)+' / '+rows.length+' · '+states[r.state][+en]+' · '+(r.ms/1000).toFixed(3)+' s\n'+r.label:
    t('SRT 또는 웹 보고서 TXT를 여세요.','Open an SRT or web report TXT.');
  for(const [id,label] of Object.entries({lang:'한국어',prev:'‹ Prev',next:'Next ›',home:'Return',approve:'Approve',fix:'Fix',hold:'Hold',pending:'Pending',copy:'Copy + markers',bring:'Import SRT'})){
    el(id).textContent=en?label:({lang:'English',prev:'‹ 이전',next:'다음 ›',home:'복귀',approve:'승인',fix:'수정',hold:'보류',pending:'미검토',copy:'복제 + 마커',bring:'SRT 가져오기'})[id];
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
bind('demo',()=>{rows=parse('1\n00:00:01,000 --> 00:00:03,000\nHello\n\n2\n00:00:02,800 --> 00:00:03,300\nWorld');i=0;});
bind('lang',()=>{en=!en;});
bind('load',async()=>{
  const f=await fs.getFileForOpening({types:['srt','txt']});
  if(!f)return;
  rows=[];i=0;rows=parse(await f.read());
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
bind('confirm',async action=>{
  if(!action)return;
  if(action.file){await api.bring(link,action.file);say(t('가져오기 확인 · 빈','Verified · root bin'));}
  else{
    const result=await api.markCopy(link,action.list);
    say(t('복제본 확인 · ','Verified copy · ')+result.copy.name+' · '+result.count);
  }
});
bind('cancel',()=>say(t('실행 취소','Disarmed')));
render();

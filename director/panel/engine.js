'use strict';
const ux=require('uxp'),pp=require('premierepro');
const fs=ux.storage.localFileSystem;
let cancelBatch=false;
document.getElementById("stop").onclick=()=>{cancelBatch=true;};
let running=false,reviewSession=null;
async function navigate(step){
  const r=reviewSession;
  check(r&&r.frames.length,'검토할 자막이 없습니다.');
  const current=await pp.Project.getActiveProject();
  check(current&&current.path===r.p.path,'Project changed');
  const seq=await current.getActiveSequence();
  check(seq&&seq.guid.toString()===r.s.guid.toString()&&seq.name===r.s.name,'Select the assembled sequence');
  const n=r.frames.length;
  const index=r.cursor<0?(step>0?0:n-1):(r.cursor+step+n)%n;
  const frame=r.frames[index];
  await r.s.setPlayerPosition(pp.TickTime.createWithTicks(String(frame*r.tb)));
  check(Math.round(Number((await r.s.getPlayerPosition()).ticks)/r.tb)===frame,'Seek failed');
  r.cursor=index;
  document.getElementById('review').textContent=(index+1)+' / '+n+' · '+frame+' f';
  const cue=r.graphics.find(c=>c.start===frame);
  document.getElementById('cue').textContent=cue?cue.text:'';
  document.getElementById('correction').value=cue?cue.text:''; return frame;
}
for(const [id,step] of [['prev',-1],['next',1]]){
 document.getElementById(id).onclick=async()=>{
   if(running)return;
   running=true;
   try{await navigate(step);}catch(e){document.getElementById('review').textContent=String(e);}
   finally{running=false;}
 };
}
const names=['picture.mp4','titles.mov','program.wav','effects.wav'];
function check(ok,msg){if(!ok)throw Error(msg);}
async function assemble(p,paths,meta,emit){
  check(!meta.flags||(Array.isArray(meta.flags)&&meta.flags.every(f=>Number.isInteger(f)&&f>=0&&f<meta.frames)),'Invalid review frames');
  check(/^27\./.test(String(ux.host.version)),'Premiere Pro 2027 required');
  check(p&&meta.schema===1&&Number.isInteger(meta.frames)&&meta.frames>0,'Project or package missing');
  const active=async()=>check((await pp.Project.getActiveProject()).path===p.path,'Project changed');
  await active();
  const root=await p.getRootItem();
  const key=x=>x.normalize('NFC');
  async function locate(){
    const result=[];
    for(const item of Array.from(await root.getItems())){
      try{
        const clip=pp.ClipProjectItem.cast(item);
        const i=paths.map(key).indexOf(key(await clip.getMediaFilePath()));
        if(i>=0&&!await clip.isOffline())result[i]=item;
      }catch(e){/* bins and sequences have no media path */}
    }
    return result;
  }
  let items=await locate();
  const missing=paths.filter((_,i)=>!items[i]);
  if(missing.length)check(await p.importFiles(missing,true,root,false),'Import failed');
  items=await locate();
  check(paths.every((_,i)=>items[i]),'Check imported media');
  await emit('Online 4/4');
  await active();
  const name='Director '+Date.now();
  const s=await p.createSequenceFromMedia(name,[pp.ClipProjectItem.cast(items[0])],root);
  check(s&&s.name===name,'New sequence failed');
  await p.openSequence(s);
  await p.setActiveSequence(s);
  const tb=Number(await s.getTimebase());
  check(Math.round(Number((await s.getEndTime()).ticks)/tb)===meta.frames,'Duration mismatch');
  await active();
  const editor=await pp.SequenceEditor.getEditor(s);
  const zero=pp.TickTime.createWithTicks('0');
  let ok=false;
  p.lockedAccess(()=>{ok=p.executeTransaction(batch=>{
    for(const [i,v,a] of [[1,1,0],[2,0,0],[3,0,1]]){
      batch.addAction(editor.createOverwriteItemAction(items[i],zero,v,a));
    }
  },'Director • titles and sound');});
  check(ok,'Assembly failed');
  for(const [i,video,index] of [[0,true,0],[1,true,1],[2,false,0],[3,false,1]]){
    const track=video?await s.getVideoTrack(index):await s.getAudioTrack(index);
    const clips=Array.from(await track.getTrackItems(pp.Constants.TrackItemType.CLIP,false));
    check(clips.length===1,'Track count '+i);
    const clip=clips[0],media=pp.ClipProjectItem.cast(await clip.getProjectItem());
    const end=Number((await clip.getEndTime()).ticks)/tb;
    check(key(await media.getMediaFilePath())===key(paths[i])&&!await media.isOffline(),'Wrong media '+i);
    await emit(names[i]+' '+end.toFixed(2));
    check(Number((await clip.getStartTime()).ticks)===0&&Math.round(end)===meta.frames,'Sync '+i);
  }
  reviewSession={p,s,frames:meta.flags||[],cursor:-1,tb,graphics:meta.graphics||[],srt:null};
  document.getElementById('review').textContent='검토 '+reviewSession.frames.length+'개 · 효과음 '+(meta.sounds||0)+'개';
  await emit('Verified • '+meta.frames+' frames');
  return s;
}
document.getElementById('assemble').onclick=async()=>{
  if(running)return;
  running=true;
  const log=document.getElementById('log');
  log.textContent='';
  const emit=async t=>{log.textContent+=t+'\n';};
  try{
    const dir=await fs.getFolder();
    if(!dir)return;
    const files=await dir.getEntries();
    const get=n=>files.find(f=>f.isFile&&f.name===n);
    check(names.concat('ready.json').every(get),'Choose a completed Director folder');
    reviewSession=null;
    await assemble(await pp.Project.getActiveProject(),names.map(n=>get(n).nativePath),JSON.parse(await get('ready.json').read()),emit);
    reviewSession.total=JSON.parse(await get('ready.json').read()).frames;
    reviewSession.dir=dir;reviewSession.srt=get('captions.srt')?.nativePath;
  }catch(e){await emit(String(e));}
  finally{running=false;}
};

async function currentSession(){
 const r=reviewSession,p=await pp.Project.getActiveProject();
 check(r&&p&&p.path===r.p.path,'먼저 결과 폴더를 조립하세요.');
 const active=await p.getActiveSequence();
 check(active&&String(active.guid)===String(r.s.guid)&&active.name===r.s.name,'조립한 시퀀스를 선택하세요.');
 return r;
}
async function importCaptions(){
 const r=await currentSession();
 check(r.srt&&!r.imported,'SRT 없음 또는 이미 가져온 파일');
 check(await r.p.importFiles([r.srt],true,await r.p.getRootItem(),false),'SRT import failed');
 r.imported=true;
 return 'SRT imported · 프로젝트에서 시퀀스 시작점으로 드래그하세요.';
}
async function placeGraphic(path,batch=false){
 const r=await currentSession();
 const cue=batch?r.graphics[0]:r.graphics.find(x=>x.start===r.frames[r.cursor]);
 check(cue&&typeof cue.text==='string'&&Number.isInteger(cue.end)&&cue.end>cue.start,'이전 또는 다음 경고로 자막을 선택하세요.');
 check(!r.tried,'시험 시퀀스를 이미 만들었습니다.');
 cancelBatch=false;
 const list=batch==='all'?r.graphics:batch?r.graphics.slice(0,12):[cue];
 serialize(list,r.tb);
 r.tried=true;
 const root=await r.p.getRootItem(),v=await r.s.getVideoTrack(0);
 const clip=Array.from(await v.getTrackItems(pp.Constants.TrackItemType.CLIP,false))[0];
 const media=pp.ClipProjectItem.cast(await clip.getProjectItem());
 const s=await r.p.createSequenceFromMedia('Graphic proof '+Date.now(),[media],root);
 check(s,'New sequence failed');
 await r.p.openSequence(s);await r.p.setActiveSequence(s);
 const editor=await pp.SequenceEditor.getEditor(s);
 const tick=f=>pp.TickTime.createWithTicks(String(f*r.tb));
 for(const [index,cue] of list.entries()){
 if(cancelBatch)return index+'개 완료 · 중단';
 if(batch==='all')document.getElementById('log').textContent=(index+1)+' / '+list.length;
 const project=await pp.Project.getActiveProject();
 check(project.path===r.p.path&&String((await project.getActiveSequence()).guid)===String(s.guid),'Stop · project or sequence changed');
 const status=await insertOne(cue,index);
 if(!batch)return status;
 check(status.includes('duration verified')&&status.includes('text verified'),(index+1)+' · '+status);
 }
 return list.length+' graphics verified · save proof separately';
 async function insertOne(cue,index){
 const inserted=Array.from(await editor.insertMogrtFromPath(path,tick(cue.start),1,0));
 check(inserted.length,'MOGRT insertion failed');
 const track=await s.getVideoTrack(1);
 const clips=Array.from(await track.getTrackItems(pp.Constants.TrackItemType.CLIP,false));
 check(clips.length===index+1,'Check template video track');
 const item=clips[index];
 const write=action=>{
   let ok=false;
   r.p.lockedAccess(()=>{ok=r.p.executeTransaction(tr=>{tr.addAction(action());},'Director · Graphic');});
   check(ok,'Edit failed');
 };
 try{write(()=>item.createSetEndAction(tick(cue.end)));}catch(_){/* preserve media with native duration */}
 await s.setPlayerPosition(tick(cue.start));
 const start=Number((await item.getStartTime()).ticks)/r.tb;
 const end=Number((await item.getEndTime()).ticks)/r.tb;
 check(Math.abs(start-cue.start)<1,'Check start');
 const durationOK=Math.abs(end-cue.end)<1;
 let updated=false;
 const chain=await item.getComponentChain();
 for(let i=0;i<await chain.getComponentCount()&&!updated;i++){
  const co=await chain.getComponentAtIndex(i);
  for(let j=0;j<await co.getParamCount()&&!updated;j++){
   const param=await co.getParam(j);
   if(!/^(caption|source text|text|소스 텍스트|자막)$/i.test(param.displayName))continue;
   try{
    const old=(await param.getStartValue()).value;
    if(old && typeof old.getText==='function' && typeof old.setText==='function'){
      await old.setText(cue.text);
      write(()=>param.createSetValueAction(param.createKeyframe(old),true));
      const actual=(await param.getStartValue()).value;
      updated=(await actual.getText())===cue.text;
      continue;
    }
    if(typeof old!=='string')continue;
    let value=cue.text;
    if(old.trim().startsWith('{')){
     const obj=JSON.parse(old);
     if(typeof obj.textEditValue!=='string')continue;
     obj.textEditValue=cue.text;value=JSON.stringify(obj);
    }
    write(()=>param.createSetValueAction(param.createKeyframe(value),true));
    const read=(await param.getStartValue()).value;
    updated=read===value;
   }catch(_){/* Some host text parameters are read-only. */}
  }
 }
 return 'MOGRT '+start+'–'+end+(durationOK?' · duration verified · ':' · 길이 수정 필요 · ')+(updated?'text verified':'텍스트 직접 입력 필요');
}
}
for(const id of ['srt','graphic','batch','all']){
 document.getElementById(id).onclick=async()=>{
  if(running)return;
  running=true;
  const status=document.getElementById('log');
  try{
   if(id==='srt')status.textContent=await importCaptions();
   else{
    const f=await fs.getFileForOpening({types:['mogrt']});
    if(f)status.textContent=await placeGraphic(f.nativePath,id==='all'?'all':id==='batch');
   }
  }catch(e){status.textContent=String(e);}
  finally{running=false;}
 };
}

function serialize(rows,tb){
 function stamp(frame){
  const ms=Math.round(frame*tb/254016000);
  const pad=(x,n=2)=>String(Math.floor(x)).padStart(n,'0');
  return pad(ms/3600000)+':'+pad(ms/60000%60)+':'+pad(ms/1000%60)+','+pad(ms%1000,3);
 }
 let end=0;
 return rows.map((c,i)=>{
  check(Number.isInteger(c.start)&&Number.isInteger(c.end)&&c.start>=end&&c.end>c.start&&c.text.trim()&&!/[\r\n\0]/.test(c.text),'Invalid cue '+(i+1));
  end=c.end;
  return (i+1)+'\n'+stamp(c.start)+' --> '+stamp(c.end)+'\n'+c.text+'\n\n';
 }).join('');
}
async function revision(text){
 const r=await currentSession();
 const cue=r.graphics.find(c=>c.start===r.frames[r.cursor]);
 check(r.dir&&cue&&text.trim(),'경고 선택 후 문구를 입력하세요.');
 const rows=r.graphics.map(c=>c===cue?{...cue,text:text.trim()}:c);
 const data=serialize(rows,r.tb);
 const file=await r.dir.createFile('Revision-'+Date.now()+'.srt',{overwrite:false});
 await file.write(data);
 check(await file.read()===data,'SRT mismatch');
 check(await currentSession()===r,'Session changed');
 check(await r.p.importFiles([file.nativePath],true,await r.p.getRootItem(),false),'SRT import failed');
 r.graphics=rows;
 document.getElementById('cue').textContent=text.trim();
 return file.name+' · '+rows.length+' cues imported';
}
document.getElementById('revise').onclick=async()=>{
 if(running)return;
 running=true;
 const log=document.getElementById('log');
 try{log.textContent=await revision(document.getElementById('correction').value);}
 catch(e){log.textContent=String(e);}
 finally{running=false;}
};

function cueFrames(events,tb,total){
 check(Array.isArray(events)&&Number.isSafeInteger(tb)&&tb>0,'Invalid effect sheet');
 return events.map(e=>{
  const n=Math.round(e.at*254016000000/tb);
  check(Number.isFinite(e.at)&&e.at>=0&&n>=0&&n<total,'Effect outside sequence');
  return n;
 });
}
for(const [id,delta] of [['fxBack',-1],['fxNext',1]]){
 document.getElementById(id).onclick=async()=>{
  if(running)return;
  running=true;
  const log=document.getElementById('log');
  try{
   const r=await currentSession();
   const files=await r.dir.getEntries();
   const find=name=>files.find(f=>f.isFile&&f.name===name);
   const guide=find('guide.json'),file=guide||find('auditions.json');
   check(file,'No effects');
   const data=JSON.parse(await file.read());
   const frames=cueFrames(guide?data.events:data,r.tb,r.total);
   check(frames.length,'No effects');
   const prev=r.fxSource===file.name?r.fxIndex:undefined;
   const i=prev===undefined?(delta>0?0:frames.length-1):(prev+delta+frames.length)%frames.length;
   check(await currentSession()===r,'Session changed');
   await r.s.setPlayerPosition(pp.TickTime.createWithTicks(String(frames[i]*r.tb)));
   check(Math.round(Number((await r.s.getPlayerPosition()).ticks)/r.tb)===frames[i],'Position mismatch');
   r.fxIndex=i;r.fxSource=file.name;
   log.textContent=(guide?'Guide':'Suggestion')+' '+(i+1)+' / '+frames.length+' · '+frames[i]+'f';
  }catch(e){log.textContent=String(e);}
  finally{running=false;}
 };
}

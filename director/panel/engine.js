'use strict';
const ux=require('uxp'),pp=require('premierepro');
const fs=ux.storage.localFileSystem;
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
  return frame;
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
  check(/^26\./.test(String(ux.host.version)),'Premiere Pro 2026 required');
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
    check(Number((await clip.getStartTime()).ticks)===0&&Math.abs(end-meta.frames)<2,'Sync '+i);
  }
  reviewSession={p,s,frames:meta.flags||[],cursor:-1,tb};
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
    await assemble(await pp.Project.getActiveProject(),names.map(n=>get(n).nativePath),JSON.parse(await get('ready.json').read()),emit);
  }catch(e){await emit(String(e));}
  finally{running=false;}
};

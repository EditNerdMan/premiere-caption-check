'use strict';
function need(value,code){if(!value)throw Error(code);}
function guid(obj){
  const value=String(obj.guid||'');
  need(value&&value!=='[object Object]','identity');
  return value;
}
function ticks(value){
  const t=Number(value.ticks);
  need(Number.isSafeInteger(t)&&t>=0,'ticks');
  return t;
}
function target(ms,link){
  const raw=ms*254016000;
  need(Number.isSafeInteger(raw)&&raw>=0&&raw<link.end,'outside');
  const result=Math.round(raw/link.tb)*link.tb;
  need(result<link.end,'outside');
  return result;
}
function host(pp,version){
  function guard(){need(/^26\./.test(String(version)),'version');}
  async function bind(){
    guard();
    const p=await pp.Project.getActiveProject();
    need(p,'project');
    const s=await p.getActiveSequence();
    need(s,'sequence');
    const tb=Number(await s.getTimebase()),end=ticks(await s.getEndTime());
    need(Number.isSafeInteger(tb)&&tb>0&&end>0,'empty');
    const zero=ticks(await s.getZeroPoint());
    return {zero,p,s,pid:guid(p),sid:guid(s),tb,end,home:ticks(await s.getPlayerPosition()),
      video:await s.getVideoTrackCount(),audio:await s.getAudioTrackCount(),captions:await s.getCaptionTrackCount()};
  }
  async function check(link){
    need(link,'connect');
    const now=await bind();
    for(const k of ['pid','sid','zero','tb','end','video','audio','captions'])need(now[k]===link[k],'changed');
    return now;
  }
  const time=t=>pp.TickTime.createWithTicks(String(t));
  async function jump(link,ms){
    const {s}=await check(link);
    const pos=ms===null?link.home:target(ms,link);
    need(await s.setPlayerPosition(time(pos))!==false,'seek');
    need(ticks(await s.getPlayerPosition())===pos,'seek');
    return pos/link.tb;
  }
  function transaction(p,title,build){
    let ok=false;
    p.lockedAccess(()=>{ok=p.executeTransaction(batch=>{for(const action of build())batch.addAction(action);},title);});
    need(ok===true,'verify');
  }
  async function list(s){
    const markers=await pp.Markers.getMarkers(s);
    return {markers,all:Array.from(await markers.getMarkers())};
  }
  async function markCopy(link,rows){
    need(rows.length>0&&rows.length<=250,'limit');
    const positions=rows.map(r=>target(r.ms,link));
    const {p,s}=await check(link);
    const baseline=(await list(s)).all.length;
    const ids=new Set(Array.from(await p.getSequences()).map(guid));
    need(ids.has(link.sid),'changed');
    await check(link);
    transaction(p,'Caption Studio · Copy',()=>[s.createCloneAction()]);
    const copies=Array.from(await p.getSequences()).filter(v=>!ids.has(guid(v)));
    need(copies.length===1,'verify');
    const copy=copies[0];
    need(guid(copy)!==link.sid&&ticks(await copy.getEndTime())===link.end&&
      Number(await copy.getTimebase())===link.tb&&ticks(await copy.getZeroPoint())===link.zero&&
      await copy.getCaptionTrackCount()===link.captions,'verify');
    const {markers,all}=await list(copy);
    const names=positions.map((_,i)=>'Caption QC '+(i+1)+' · '+rows[i].state);
    await check(link);
    transaction(p,'Caption Studio · Review markers',()=>positions.map((t,i)=>
      markers.createAddMarkerAction(names[i],'Comment',time(t),time(link.tb),'Caption Studio 26')));
    const saved=(await list(copy)).all;
    need(saved.length===all.length+positions.length&&(await list(s)).all.length===baseline,'verify');
    const found=new Set();
    for(const m of saved)found.add((await m.getName())+'@'+ticks(await m.getStart()));
    need(names.every((name,i)=>found.has(name+'@'+positions[i])),'verify');
    return {copy,count:positions.length};
  }
  async function bring(link,file){
    need(file&&/\.srt$/i.test(file.name)&&file.nativePath,'file');
    const {p}=await check(link);
    const root=await p.getRootItem();
    const before=Array.from(await root.getItems());
    const same=v=>String(v.name).normalize('NFC').toLowerCase()===file.name.normalize('NFC').toLowerCase();
    need(!before.some(same),'duplicate');
    await check(link);
    need(await p.importFiles([file.nativePath],true,root,false),'import');
    const after=Array.from(await root.getItems()),added=after.filter(same);
    need(after.length===before.length+1&&added.length===1,'verify');
    const path=await pp.ClipProjectItem.cast(added[0]).getMediaFilePath();
    need(path&&path.normalize('NFC')===file.nativePath.normalize('NFC'),'verify');
  }
  async function captionRanges(link){
    const {s,captions,tb}=await check(link);
    const intervals=[];
    try{
      for(let i=0;i<captions;i++){
        const track=await s.getCaptionTrack(i);
        const clips=await track.getTrackItems(pp.Constants.TrackItemType.CLIP,false);
        need(clips&&Number.isInteger(clips.length),'unreadable');
        for(const clip of Array.from(clips)){
          const start=ticks(await clip.getStartTime())/tb,end=ticks(await clip.getEndTime())/tb;
          need(end>start,'unreadable');
          intervals.push({track:i,start,end});
        }
      }
    }catch(e){throw Error('unreadable');}
    await check(link);
    return intervals;
  }
  return {bind,check,jump,markCopy,bring,captionRanges};
}
module.exports={host,target};

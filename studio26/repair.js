'use strict';
const {parse}=require('./queue.js');
function need(value,error='format'){if(!value)throw Error(error);}
function cues(text){
  const rows=parse(text);
  need(rows.length&&rows.every(r=>Number.isInteger(r.end)));
  const blocks=text.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n').trim().split(/\n[ \t]*\n+/);
  return rows.map((r,i)=>{
    const lines=blocks[i].split('\n');
    if(/^\d+$/.test(lines[0].trim()))lines.shift();
    lines.shift();
    const body=lines.join('\n');
    need(body.trim()&&!body.includes('-->'));
    return {ms:r.ms,end:r.end,body};
  });
}
function prepare(text,revision){
  const original=cues(text),other=revision===undefined?null:cues(revision);
  if(other)need(other.length===original.length&&other.every((r,i)=>r.ms===original[i].ms),'pair');
  const items=original.map((a,i)=>{
    const next=original[i+1];
    const end=next&&next.ms>a.ms?Math.min(next.ms,a.end):a.end;
    const body=a.body.split('\n').map(v=>v.trim().replace(/[ \t]+/g,' ')).join('\n');
    const b=other?other[i]:{ms:a.ms,end,body};
    return {a,b,changed:a.end!==b.end||a.body!==b.body,selected:false};
  });
  return {text,items};
}
function stamp(ms){
  const pad=n=>String(n).padStart(2,'0');
  return pad(Math.floor(ms/3600000))+':'+pad(Math.floor(ms/60000)%60)+':'+pad(Math.floor(ms/1000)%60)+','+String(ms%1000).padStart(3,'0');
}
function preview(plan,i){
  const r=plan.items[i];
  const line=x=>stamp(x.end)+' · '+x.body;
  return line(r.a)+(r.changed?'\n→ '+line(r.b):'');
}
function build(plan,link,existing=[]){
  const chosen=[],output=[],conflicts=[];
  const frame=ms=>Math.round(ms*254016000/link.tb);
  const intervals=existing.slice().sort((a,b)=>a.start-b.start);
  let last=0,k=0;
  for(let i=0;i<plan.items.length;i++){
    const item=plan.items[i],r=item.selected?item.b:item.a;
    const start=frame(r.ms),end=frame(r.end);
    need(start>=last&&end>start&&end*link.tb<=link.end,'timing');
    last=end;
    while(k<intervals.length&&intervals[k].end<=start)k++;
    if(k<intervals.length&&intervals[k].start<end)conflicts.push(i);
    if(item.selected&&item.changed)chosen.push({ms:r.ms,state:'edit #'+(i+1)});
    output.push((i+1)+'\n'+stamp(r.ms)+' --> '+stamp(r.end)+'\n'+r.body);
  }
  need(chosen.length>0&&chosen.length<=250,'changes');
  const text=output.join('\n\n')+'\n';
  need(cues(text).length===output.length);
  return {chosen,text,conflicts};
}
async function writePair(folder,plan,out,tag){
  const save=async(suffix,text)=>{
    const f=await folder.createFile('Studio-'+tag+'-'+suffix+'.srt',{overwrite:false});
    await f.write(text);
    need(await f.read()===text,'verify');
    return f;
  };
  await save('backup',plan.text);
  return save('edited',out.text);
}
// Each expected interval must occur once on the same track.
// Text and styling are not part of this comparison.
function match(plan,link,existing){
  need(plan,'format');
  const frame=ms=>Math.round(ms*254016000/link.tb);
  const expected=plan.items.map(item=>{
    const r=item.selected?item.b:item.a;
    return frame(r.ms)+':'+frame(r.end);
  });
  const tracks=new Map();
  for(const {track,start,end} of existing){
    if(!tracks.has(track))tracks.set(track,new Map());
    const counts=tracks.get(track),key=start+':'+end;
    counts.set(key,(counts.get(key)||0)+1);
  }
  let best={track:null,hits:0,extra:existing.length,first:0};
  for(const [track,counts] of tracks){
    let hits=0,first=-1,extra=0;
    expected.forEach((key,i)=>{
      if(counts.get(key)){counts.set(key,counts.get(key)-1);hits++;}
      else if(first<0)first=i;
    });
    for(const n of counts.values())extra+=n;
    if(best.track===null||hits>best.hits||(hits===best.hits&&extra<best.extra))
      best={track,hits,extra,first};
  }
  return best;
}
module.exports={prepare,preview,build,writePair,match};

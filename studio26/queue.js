'use strict';
const {inspectCaptions}=require('./audit.js');
const statuses={'미검토':'pending','수정 필요':'fix','보류':'hold','승인':'approved','검토 완료':'reviewed',
  'Pending':'pending','Needs changes':'fix','On hold':'hold','Approved':'approved','Reviewed':'reviewed'};
function stamp(t){
  const m=/^(\d{2,3}):([0-5]\d):([0-5]\d)[,.](\d{3})$/.exec(t);
  if(!m)throw Error('format');
  return ((+m[1]*60 + +m[2])*60 + +m[3])*1000 + +m[4];
}
function span(value){
  const parts=value.split(' – ');
  if(parts.length!==2||stamp(parts[0])>=stamp(parts[1]))throw Error('format');
  return stamp(parts[0]);
}
function readRows(text){
  if(typeof text!=='string'||text.length>2000000||/[\0\uFFFD]/.test(text))throw Error('format');
  const lines=text.replace(/^\uFEFF/,'').trim().split(/\r?\n/);
  const review=lines[0].startsWith('Caption Review · ');
  const qc=lines[0].startsWith('Caption Translate QC · ');
  if(!review&&!qc){
    return inspectCaptions(text,12).map(r=>{
      if(r.start===undefined)throw Error('format');
      return {ms:r.start,end:r.end,label:'#'+r.n+' '+(r.flags.join(', ')||'SRT'),state:r.flags.length?'fix':'pending'};
    });
  }
  const count=Number(lines[0].split(' · ').pop());
  const rows=lines.slice(review?2:3);
  if(!rows.length||rows.length!==count||count>20000)throw Error('format');
  return rows.map(line=>{
    if(review){
      const [id,stage,status,ranges,...extra]=line.split(' · ');
      if(extra.length||!/^#\d+$/.test(id)||!/^([12]단계|Stage [12])$/.test(stage)||
         !Object.prototype.hasOwnProperty.call(statuses,status))throw Error('format');
      const pair=ranges.split(' → ');
      if(pair.length!==2)throw Error('format');
      const [a,b]=pair.map(v=>v==='—'?null:span(v));
      if(a===null&&b===null)throw Error('format');
      return {ms:b===null?a:b,label:id+' '+stage+(b===null?' · before':' · after'),state:statuses[status]};
    }
    const parts=line.split(' | ');
    if(parts.length!==4||!parts[1].includes(' → '))throw Error('format');
    return {ms:span(parts[0]),label:'QC '+parts[1].slice(0,48)+' '+parts[3].slice(0,70),state:parts[3]==='—'?'reviewed':'fix'};
  });
}
function openRows(rows){return rows.filter(r=>['pending','fix','hold'].includes(r.state));}

// Local change detector only. Never serialize the subtitle text or file paths.
function parse(text){
  const rows=readRows(text);
  let a=1,b=7;
  for(let n=0;n<text.length;n++){
    const x=text.charCodeAt(n);
    a=(Math.imul(a,31)+x)>>>0;
    b=(Math.imul(b,65599)+x)>>>0;
  }
  rows.input=[text.length,a,b].join('-');
  return rows;
}
function identity(link,rows){
  if(!rows.length||!rows.input)throw Error('format');
  return ['studio26-v1',link.pid,link.sid,link.zero,link.tb,link.end,
    link.video,link.audio,link.captions,rows.input];
}
function pack(link,rows,i){
  return JSON.stringify({key:identity(link,rows),i,states:rows.map(r=>r.state)});
}
function restore(data,link,rows){
  const mismatch=()=>{throw Error('mismatch');};
  if(typeof data!=='string'||data.length>2000000)mismatch();
  let saved;
  try{saved=JSON.parse(data);}catch(e){mismatch();}
  if(!saved||JSON.stringify(saved.key)!==JSON.stringify(identity(link,rows))||
    !Number.isInteger(saved.i)||!rows[saved.i]||!Array.isArray(saved.states)||
    saved.states.length!==rows.length||saved.states.some(s=>!Object.values(statuses).includes(s)))mismatch();
  const copy=rows.map((r,n)=>({...r,state:saved.states[n]}));
  copy.input=rows.input;
  return {rows:copy,i:saved.i};
}
function scan(rows,link,target){
  const bad=[];
  rows.forEach((r,i)=>{
    try{target(r.ms,link);}
    catch(e){if(e.message!=='outside')throw e;bad.push(i);return;}
    if(r.end!==undefined&&Math.round(r.end*254016000/link.tb)*link.tb>link.end)bad.push(i);
  });
  return bad;
}
module.exports={parse,openRows,pack,restore,scan};

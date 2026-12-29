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
function parse(text){
  if(typeof text!=='string'||text.length>2000000||/[\0\uFFFD]/.test(text))throw Error('format');
  const lines=text.replace(/^\uFEFF/,'').trim().split(/\r?\n/);
  const review=lines[0].startsWith('Caption Review · ');
  const qc=lines[0].startsWith('Caption Translate QC · ');
  if(!review&&!qc){
    return inspectCaptions(text,12).map(r=>{
      if(r.start===undefined)throw Error('format');
      return {ms:r.start,label:'#'+r.n+' '+(r.flags.join(', ')||'SRT'),state:r.flags.length?'fix':'pending'};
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
module.exports={parse,openRows};

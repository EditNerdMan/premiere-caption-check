'use strict';
const {inspectCaptions}=require('./audit.js');
const {speech}=require('./speech.js');
const presets=[
  {name:'Broadcast',cps:12,width:26,lines:2,min:800,max:7000},
  {name:'Single',cps:12,width:27,lines:1,min:800,max:7000},
  {name:'Fast',cps:17,width:32,lines:2,min:600,max:7000}
];
function profile(data){
  const p={name:'Custom'};
  for(const [key,limit] of Object.entries({cps:80,width:120,lines:6,min:60000,max:60000})){
    if(!data||!Number.isInteger(data[key])||data[key]<1||data[key]>limit)throw Error('profile');
    p[key]=data[key];
  }
  if(p.min>p.max)throw Error('profile');
  return p;
}
function ratio(x,y){return y?Number((100*x/y).toFixed(2)):null;}
function compare(source,reference,terms=[],transfer=false,mode='keep'){
  const left=speech(source,terms,mode).items,right=speech(reference).items;
  const index=items=>{
    const m=new Map();
    for(const {a} of items){
      const k=a.ms+'-'+a.end;
      m.set(k,m.has(k)?null:a.body.normalize('NFC'));
    }
    return m;
  };
  const from=index(left),to=index(right);
  const stats={source:left.length,reference:right.length,paired:0,same:0,correct:0,falseAlarm:0,miss:0,wrong:0};
  if(transfer){
    const items=left.map(({a})=>{
      const key=a.ms+'-'+a.end,body=from.get(key),ref=to.get(key);
      const changed=Boolean(body&&ref&&body!==ref);
      return {a,b:{...a,body:changed?ref:a.body},changed,selected:false};
    });
    return {text:source,speech:true,items};
  }
  const outcomes=left.map(({a,b})=>{
    const key=a.ms+'-'+a.end,ref=to.get(key),body=from.get(key);
    if(!body||!ref)return 'unpaired';
    stats.paired++;
    const edit=b.body.normalize('NFC');
    const k=body===ref?(edit===body?'same':'falseAlarm'):(edit===body?'miss':edit===ref?'correct':'wrong');
    stats[k]++;return k;
  });
  const s=stats;
  s.extraSource=s.source-s.paired;s.extraReference=s.reference-s.paired;
  s.differences=s.correct+s.wrong+s.miss;
  s.precision=ratio(s.correct,s.correct+s.falseAlarm+s.wrong);
  s.recall=ratio(s.correct,s.correct+s.miss+s.wrong);
  s.falseAlarmRate=ratio(s.falseAlarm,s.falseAlarm+s.same);
  s.missRate=ratio(s.miss+s.wrong,s.miss+s.wrong+s.correct);
  return {stats,outcomes};
}
function audit(text,p=presets[0],reference=null,terms=[],mode='keep'){
  if(typeof text!=='string'||/[\0\uFFFD]/.test(text)||/^\s*Caption (Review|Translate QC)/.test(text))throw Error('format');
  if(!presets.includes(p))p=profile(p);
  const inspected=inspectCaptions(text,p.cps);
  const blocks=text.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n').trim().split(/\n[ \t]*\n+/);
  const comparison=reference===null?null:compare(text,reference,terms,false,mode);
  const rows=inspected.map((r,i)=>{
    const flags=r.flags.slice();
    const stop=flags.some(x=>x!=='fast');
    if(r.start!==undefined){
      const lines=blocks[i].trim().split('\n');
      if(/^\d+$/.test(lines[0].trim()))lines.shift();
      lines.shift();
      if(lines.length>p.lines)flags.push('lines');
      if(lines.some(l=>Array.from(l.normalize('NFC').replace(/<[^>]*>/g,'')).length>p.width))flags.push('width');
      if(r.end-r.start<p.min)flags.push('short');
      if(r.end-r.start>p.max)flags.push('long');
      if(lines.some(l=>l.includes('-->')))flags.push('separator');
    }
    const outcome=comparison?comparison.outcomes[i]:'';
    const level=stop||flags.includes('separator')?'STOP':flags.length?'REVIEW':'OK';
    return {n:r.n,start:r.start,end:r.end,speed:r.speed,level,flags,outcome};
  });
  const stop=rows.filter(x=>x.level==='STOP').length,review=rows.filter(x=>x.level==='REVIEW').length;
  return {profile:p,mode,rows,stop,review,score:ratio(rows.length-stop-review,rows.length),
    risk:stop?'STOP':review?'REVIEW':'OK',stats:comparison?comparison.stats:null};
}
function reports(q){
  const meta={...q.profile,mode:q.mode,total:q.rows.length,stop:q.stop,review:q.review,score:q.score,risk:q.risk,...q.stats};
  const keys=Object.keys(meta);
  const heading=['cue','start_ms','end_ms','cps_measured','level','flags','comparison'];
  const body=q.rows.map(r=>[r.n,r.start,r.end,r.speed,r.level,r.flags.join('|'),r.outcome]);
  const values=keys.map(k=>meta[k]===null?'N/A':meta[k]);
  const csv='\uFEFF'+[[...heading,...keys],...body.map(a=>a.concat(values))].map(a=>a.join(',')).join('\r\n')+'\r\n';
  const html='<!doctype html><html lang="en"><meta charset="utf-8"><title>Caption Studio 26 | QC</title>'+
    '<style>body{font:16px system-ui;margin:4%;color:#132838}table{border-collapse:collapse;width:100%}th,td{padding:8px;border-bottom:1px solid #ccc;text-align:left}.STOP{color:#ad1533}.REVIEW{color:#855100}span{display:inline-block;padding:6px;background:#edf6fa;margin:3px}</style>'+
    '<h1>Caption Studio 26 · '+q.risk+'</h1><p>Score = % of cues with no technical flags. Review audio, text and style separately.</p>'+
    keys.map((k,i)=>'<span>'+k+' <b>'+values[i]+'</b></span>').join('')+
    '<p>Comparison uses unique, identical millisecond boundaries. Rates are percentages. N/A means no denominator.</p>'+
    '<table><thead><tr><th>'+heading.join('</th><th>')+'</th></tr></thead><tbody>'+
    body.map(a=>'<tr class="'+a[4]+'"><td>'+a.join('</td><td>')+'</td></tr>').join('')+'</tbody></table></html>';
  return {csv,html};
}
async function saveReports(q,folder,tag){
  for(const [ext,data] of Object.entries(reports(q))){
    const f=await folder.createFile('QC-'+tag+'.'+ext,{overwrite:false});
    await f.write(data);
    if((await f.read()).replace(/^\uFEFF/,'')!==data.replace(/^\uFEFF/,''))throw Error('verify');
  }
}
// Only recurring spelling variants. Unchanged examples veto a global change.
function learnTerms(source,reference){
  const plan=compare(source,reference,[],true);
  const pairs=new Map(),seen=new Map();
  const token=/^[A-Za-z가-힣]{2,24}$/;
  for(const {a,b,changed} of plan.items){
    const src=a.body.split(/\s+/),dst=b.body.split(/\s+/);
    for(const w of src)seen.set(w,(seen.get(w)||0)+1);
    if(!changed||src.length!==dst.length)continue;
    const diff=src.map((w,i)=>w!==dst[i]?i:-1).filter(i=>i>=0);
    if(diff.length!==1)continue;
    const i=diff[0],x=src[i],y=dst[i];
    if(!token.test(x)||!token.test(y)||x.length!==y.length)continue;
    if(x.toLowerCase()!==y.toLowerCase()&&Array.from(x).filter((c,n)=>c!==y[n]).length!==1)continue;
    const v=pairs.get(x)||{to:y,n:0};
    if(v.to===y)v.n++;
    pairs.set(x,v);
  }
  const accepted=[];
  for(const [x,v] of pairs){
    if(v.n>=2&&v.n===seen.get(x))accepted.push([x,v.to]);
  }
  if(accepted.length>200)throw Error('dictionary');
  return accepted;
}
module.exports={learnTerms,referencePlan:(a,b)=>compare(a,b,[],true),presets,profile,compare,audit,reports,saveReports};

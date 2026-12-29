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
function compare(source,reference,terms=[],transfer=false,mode='keep',model=null){
  const left=(model?patternPlan(source,model,terms,mode):speech(source,terms,mode)).items,right=speech(reference).items;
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
      return {a,paired:Boolean(body&&ref),b:{...a,body:changed?ref:a.body},changed,selected:false};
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

// Learn bounded, literal word spans. No regex or executable rules from files.
function spanChange(a,b){
  const x=a.split(' '),y=b.split(' ');
  let i=0,j=0;
  while(i<x.length&&x[i]===y[i])i++;
  while(j<Math.min(x.length,y.length)-i&&x[x.length-j-1]===y[y.length-j-1])j++;
  const from=x.slice(i,x.length-j).join(' '),to=y.slice(i,y.length-j).join(' ');
  const edge=!i?'start':!j?'end':'mid';
  const kind=!from?'insert':!to?'cut':from.replace(/ /g,'')===to.replace(/ /g,'')?'space':'replace';
  return {from,to,edge,kind};
}
function location(body,r){
  const full=' '+body+' ',key=' '+r.from+' ',pos=full.indexOf(key);
  if(pos<0||full.indexOf(key,pos+1)>=0)return -1;
  return (pos===0?'start':pos+r.from.length===body.length?'end':'mid')===r.edge?pos:-1;
}
const simple=s=>/^[가-힣A-Za-z0-9]+(?: [가-힣A-Za-z0-9]+){0,2}$/.test(s)&&s.length<=24;
const risky=s=>/[0-9]|^(안|못|아니|없|않)| (안|못|아니|없|않)|않|없|말아|말자|금지|불가|절대/.test(s);
const plain=s=>s.length<=180&&!/[\n<>\[\]{}@/:]|  |^[-–—]|www\./.test(s);
function trainPatterns(pairs){
  const history=[],samples=[],seen=new Set(),pool=new Map();
  const stats={cut:0,insert:0,replace:0,space:0,paired:0};
  for(const [source,reference] of pairs){
    const rows=compare(source,reference,[],true).items;
    for(const {a,b,paired} of rows){
      if(!paired)continue;
      const k=a.ms+'-'+a.end;
      const x=a.body.normalize('NFC'),y=b.body.normalize('NFC');
      const id=JSON.stringify([k,x,y]);
      if(seen.has(id))continue;
      seen.add(id);stats.paired++;
      if(plain(x))samples.push(x);
      const prefix=(x.match(/^[^\n/]{1,20} \/ /)||[''])[0];
      if(y.startsWith(prefix)&&plain(x.slice(prefix.length)))history.push([x.slice(prefix.length),y.slice(prefix.length)]);
      if(x===y)continue;
      const r=spanChange(x,y);
      stats[r.kind]++;
      if(!plain(x)||!plain(y)||!simple(r.from)||(r.to&&!simple(r.to))||location(x,r)<0)continue;
      const key=JSON.stringify(r);
      if(!pool.has(key))pool.set(key,{...r,n:0});
      pool.get(key).n++;
    }
  }
  const rules=[];
  for(const r of pool.values()){
    if(r.n<2)continue;
    const hits=samples.filter(x=>location(x,r)>=0);
    const support=r.n;
    if(support*2<hits.length)continue;
    const safe=support===hits.length&&r.kind==='space'&&!risky(r.from)&&!risky(r.to);
    rules.push({...r,total:hits.length,safe});
    if(rules.length>=100)break;
  }
  return {rules,stats,counts:edgeCounts(history)};
}
function patternPlan(text,model,terms=[],mode='keep'){
  const plan=speech(text,terms,mode);
  plan.patterns=true;
  for(const row of plan.items){
    const x=row.a.body;
    if(row.changed||!plain(x)||row.flags.includes('protected')||terms.some(pair=>pair.some(w=>x.includes(w))))continue;
    const hits=model.rules.filter(r=>location(x,r)>=0);
    if(hits.length!==1)continue;
    const r=hits[0];
    row.pattern=r;row.flags.push('pattern');
    if(r.safe){
      row.b.body=x.replace(r.from,r.to);
      row.changed=true;
    }
  }
  return plan;
}
module.exports.trainPatterns=trainPatterns;
module.exports.patternPlan=patternPlan;

// Only aggregate evidence for this closed vocabulary leaves the session.
const particles=['네','어','음','아','뭐','이제','사실','약간','그렇죠'];
function edgeCounts(samples){
  const counts=[];
  for(const word of particles)for(const edge of ['start','end']){
    let n=0,total=0;
    for(const [x,y] of samples){
      const rest=trimEdge(x,word,edge);
      if(!rest)continue;
      total++;
      if(rest===y)n++;
    }
    if(n)counts.push({word,edge,n,total});
  }
  return counts;
}
function trimEdge(x,word,edge){
  if(edge==='start'&&x.startsWith(word+' '))return x.slice(word.length+1);
  if(edge==='end'&&x.endsWith(' '+word))return x.slice(0,-word.length-1);
  return '';
}
function readStyle(raw){
  if(typeof raw!=='string'||raw.length>4096)throw Error('style');
  let data;
  try{data=JSON.parse(raw);}catch(e){throw Error('style');}
  if(!data||data.format!=='caption-context-1'||!Array.isArray(data.counts)||
     !data.counts.length||data.counts.length>particles.length*2)throw Error('style');
  const seen=new Set();
  const counts=data.counts.map(v=>{
    if(!v||!particles.includes(v.word)||!['start','end'].includes(v.edge)||
      !Number.isInteger(v.n)||!Number.isInteger(v.total)||v.n<1||v.total<v.n||
      v.total>1000000||seen.has(v.word+v.edge))throw Error('style');
    seen.add(v.word+v.edge);
    return {word:v.word,edge:v.edge,n:v.n,total:v.total};
  });
  return {counts,rules:[]};
}
function saveStyle(model){
  const raw=JSON.stringify({format:'caption-context-1',counts:model.counts});
  const {counts}=readStyle(raw);
  return JSON.stringify({format:'caption-context-1',counts},null,2);
}
function dialoguePlan(text,model,terms=[],mode='keep'){
  const plan=patternPlan(text,model,terms,mode);
  plan.dialogue=true;
  for(const [i,row] of plan.items.entries()){
    const x=row.a.body.slice(row.speaker.length);
    if(row.changed||!plain(x)||row.flags.includes('protected')||risky(x)||
      /[?!“”"'‘’]/.test(x)||terms.some(pair=>pair.some(w=>x.includes(w))))continue;
    const hits=[];
    for(const r of model.counts||[]){
      if(r.n<2||r.n*2<r.total)continue;
      const rest=trimEdge(x,r.word,r.edge);
      if(!rest||rest.length<6||!rest.includes(' ')||rest.split(' ').includes(r.word))continue;
      const j=r.edge==='start'?i-1:i+1,other=plan.items[j];
      if(!other||other.speaker!==row.speaker||other.flags.includes('protected'))continue;
      const gap=j<i?row.a.ms-other.a.end:other.a.ms-row.a.end;
      if(gap<0||gap>1200||/[?？]$/.test(other.a.body))continue;
      // A leading 네 can be possessive. Require a comma-free response on the
      // adjoining cue before offering this ambiguous cut.
      if(r.edge==='start'&&r.word==='네'&&!/(^| )네$/.test(other.a.body))continue;
      if(r.edge==='start'&&r.word==='뭐')continue;
      hits.push({r,rest,gap});
    }
    if(hits.length!==1)continue;
    const {r,rest,gap}=hits[0];
    if(row.pattern&&row.pattern.from!==r.word)continue;
    row.pattern={from:r.word,to:'',kind:'context',edge:r.edge,gap,n:r.n,total:r.total,safe:false};
    if(!row.flags.includes('pattern'))row.flags.push('pattern');
    row.b.body=row.speaker+rest;
    row.changed=true;
  }
  return plan;
}
Object.assign(module.exports,{dialoguePlan,readStyle,saveStyle});

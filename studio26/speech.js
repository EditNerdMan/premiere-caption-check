'use strict';
const {prepare}=require('./repair.js');
const width=s=>Array.from(s).length;
const rules=[
  [/([가-힣]는)(건가요|거죠|거예요|것입니다)(?=$|[\s.,?!])/g,'$1 $2'],
  [/몇일(?=$|[은이면에간도을이나\s.,?!])/g,'며칠'],
  [/됬/g,'됐'],[/되요(?=$|[\s.,?!])/g,'돼요'],[/할께요/g,'할게요'],
  [/거에요(?=$|[\s.,?!])/g,'거예요'],
  [/([할될볼갈올줄먹읽])수[ \t]*(있|없)/g,'$1 수 $2'],
  [/(^|\s)수(있|없)/g,'$1수 $2'],
  [/(것)(같[아은다네습지])/g,'$1 $2']
];
function dictionary(text){
  const invalid=()=>{throw Error('dictionary');};
  if(typeof text!=='string'||text.length>16000||/[\0\uFFFD]/.test(text))invalid();
  const terms=new Map();
  for(const line of text.replace(/^\uFEFF/,'').split(/\r?\n/)){
    if(!line.trim()||line.startsWith('#'))continue;
    const parts=line.split('\t').map(v=>v.trim());
    if(parts.length>2||parts.some(v=>!v||width(v)>50||/[<>\r]/.test(v))||
       terms.has(parts[0])||terms.size>=200)invalid();
    terms.set(parts[0],parts[1]||parts[0]);
  }
  return Array.from(terms).sort((a,b)=>b[0].length-a[0].length);
}
function splitLine(s,protectedTerms){
  if(width(s)<=26||width(s)>52||s.includes('\n')||/\s{2,}/.test(s)||!/[가-힣]/.test(s))return s;
  let best=Infinity,cut=-1;
  const blocked=new Set();
  for(const term of protectedTerms){
    let at=s.indexOf(term);
    while(at>=0){
      for(let j=at;j<at+term.length;j++)blocked.add(j);
      at=s.indexOf(term,at+1);
    }
  }
  for(let i=1;i<s.length-1;i++){
    if(s[i]!==' '||blocked.has(i))continue;
    const left=s.slice(0,i),right=s.slice(i+1),a=width(left),b=width(right);
    if(Math.min(a,b)<6||Math.max(a,b)>26||/(^| )(안|못|그|이|저|한|두|세|할|될|볼|수|[0-9,.]+)$/.test(left)||
       /^(수|것|거|때|등|명|개|원|년|월|일|번|있는|없는|같은)([ ,.?!]|$)/.test(right))continue;
    const score=Math.abs(a-b)-(/[,.?!]$/.test(left)?10:/[고면서요다]$/.test(left)?4:0);
    if(score<best){best=score;cut=i;}
  }
  return cut<0?s:s.slice(0,cut)+'\n'+s.slice(cut+1);
}
function speech(text,terms=[]){
  const plan=prepare(text);
  plan.speech=true;
  const names=terms.reduce((a,pair)=>a.concat(pair),[]);
  const matcher=terms.length?new RegExp(terms.map(([a])=>a.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')).join('|'),'g'):null;
  const lookup=new Map(terms);
  const counts={};
  for(const item of plan.items){
    const {a}=item,flags=new Set();
    const prefix=(a.body.match(/^[^\n/]{1,20} \/ /)||[''])[0];
    const raw=a.body.slice(prefix.length);
    let body=raw;
    const locked=/[<>\[\]{}]|https?:|www\.|@|^\s*[-–—]|\n\s*[-–—]/m.test(raw);
    if(!locked&&/[가-힣]/.test(raw)){
      const clean=s=>{
        let result=s.replace(/[ \t]{2,}/g,' ');
        for(const [pattern,to] of rules)result=result.replace(pattern,to);
        if(result!==s)flags.add('ko');
        return result;
      };
      if(matcher){
        let pos=0,m;body='';matcher.lastIndex=0;
        while((m=matcher.exec(raw))){
          const to=lookup.get(m[0]);
          if(to!==m[0])flags.add('term');
          body+=clean(raw.slice(pos,m.index))+to;
          pos=matcher.lastIndex;
        }
        body+=clean(raw.slice(pos));
      }else body=clean(raw);
      const wrapped=splitLine(prefix+body,prefix?[...names,prefix]:names);
      if(wrapped!==prefix+body){flags.add('wrap');body=wrapped.slice(prefix.length);}
    }
    const cps=Math.ceil(width(raw.replace(/\s+/g,' '))*1000/(a.end-a.ms));
    if(cps>12)flags.add('fast');
    if((prefix+body).split('\n').some(v=>width(v)>26))flags.add('long');
    if(/(?:^|\s)([가-힣]{1,12})(?:\s+\1){2,}(?=\s|$)/.test(raw))flags.add('repeat');
    if(locked)flags.add('protected');
    item.b={...a,body:prefix+body};
    item.changed=item.b.body!==a.body;
    item.flags=Array.from(flags);
    item.cps=cps;
    for(const f of flags)counts[f]=(counts[f]||0)+1;
  }
  plan.counts=counts;
  return plan;
}
function summary(plan){
  return {cues:plan.items.length,changes:plan.items.filter(x=>x.changed).length,...plan.counts};
}
function textEdits(plan){
  if(!plan.speech)throw Error('format');
  const chosen=[];
  const blocks=plan.text.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n').trim().split(/\n[ \t]*\n+/);
  const text=blocks.map((block,i)=>{
    const {a,b,selected,changed}=plan.items[i];
    if(!selected||!changed)return block;
    if(!block.endsWith(a.body)||a.ms!==b.ms||a.end!==b.end)throw Error('format');
    chosen.push(i);
    return block.slice(0,-a.body.length)+b.body;
  }).join('\n\n')+'\n';
  if(!chosen.length)throw Error('changes');
  const check=prepare(text).items;
  if(check.length!==plan.items.length||check.some(({a},i)=>{
    const r=plan.items[i],expected=r.selected?r.b:r.a;
    return a.ms!==expected.ms||a.end!==expected.end||a.body!==expected.body;
  }))throw Error('format');
  return {text,chosen};
}
async function batch(files,terms){
  const totals={files:0,failed:0,cues:0,changes:0,ko:0,term:0,fast:0,wrap:0,long:0,repeat:0};
  if(!files.length||files.length>100)throw Error('batch');
  for(const file of files){
    try{
      const stats=summary(speech(await file.read(),terms));
      for(const key of Object.keys(stats))totals[key]=(totals[key]||0)+stats[key];
      totals.files++;
    }catch(e){totals.failed++;}
  }
  return totals;
}
module.exports={dictionary,speech,summary,textEdits,batch};

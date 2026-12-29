'use strict';
const {referencePlan}=require('./delivery.js');
const {speech,context}=require('./speech.js');

// Detectors are warning signals. Matching signals do not prove equivalence.
const signals=[
  ['number',/\d+(?:[.,:]\d+)*(?:%|원|명|시|분|초|년|월|일|배|만|억|kg|km)?/gi],
  ['negation',/(?:^|\s)(?:안|못|아니|절대|금지)|않|없|말아|불가/g],
  ['question',/[?？]|(?:나요|까요|니|냐|는지)$/g],
  ['intent',/아마|반드시|무조건|가능|필요|해야|할 수도|할 수|예정|희망/g],
  ['identity',/[A-Za-z]+|[가-힣]{2,6}(?:님|씨|선생님|교수|감독)(?=\s|$|[은는이가])/g]
];
function split(body){
  const speaker=(body.match(/^[^\n/]{1,20} \/ /)||[''])[0];
  return {speaker,x:body.slice(speaker.length)};
}
function risks(a,b){
  const left=split(a),right=split(b),flags=[];
  if(left.speaker!==right.speaker)flags.push('speaker');
  for(const [name,re] of signals){
    const signature=x=>(x.match(re)||[]).map(s=>s.trim()).join('|');
    if(signature(left.x)!==signature(right.x))flags.push(name);
  }
  if(left.x.length>=8&&right.x.length*2<left.x.length)flags.push('short');
  return flags;
}
function auditMeaning(source,ref){
  const results=[];
  for(const [i,r] of referencePlan(source,ref).items.entries()){
    if(!r.changed)continue;
    const flags=risks(r.a.body,r.b.body);
    if(flags.length)results.push({i,flags,a:r.a.body,b:r.b.body});
  }
  return results;
}
// Supervised nearest neighbours. Retain categorical features, never dialogue.
const fillers=['네','네네','네네네','어','음','아','뭐','약간','그냥','이제','사실'];
function candidates(plan,i){
  const row=plan.items[i],{x}=split(row.a.body);
  if(!/^[가-힣]+(?: [가-힣]+){2,30}$/.test(x)||x.length>120||
    /(?:^| )(?:안|못|아니|절대)|않|없|금지|말아|님|씨|(?:나요|까요|니|냐)$/.test(x))return [];
  const words=x.split(' '),[prev,next]=context(plan,i);
  const around=s=>!s?0:/[?？]$/.test(s)?1:/[다요죠]$/.test(s)?2:3;
  const found=[];
  for(const [k,word] of words.entries()){
    if(!fillers.includes(word)||words.lastIndexOf(word)!==k||words.indexOf(word)!==k)continue;
    const edge=k===0?0:k===words.length-1?2:1;
    if((edge===0&&(!prev||around(prev)===1))||(edge===2&&!next&&!/[다요죠]$/.test(words[k-1])))continue;
    if(word==='네'&&edge!==2)continue;
    const rest=words.filter((_,j)=>j!==k).join(' ');
    if(rest.length<5||risks(x,rest).length)continue;
    const f=[around(prev),around(next),around(words[k-1]),around(words[k+1]),
      Math.min(4,Math.floor(words.length/3)),Math.min(4,Math.floor(row.cps/4)),
      Number(/(다|요|죠)$/.test(x)),Number(!!row.speaker)];
    found.push({key:word+edge,f,rest:row.speaker+rest,word});
  }
  return found;
}
function learnAI(pairs){
  const groups=new Map(),seen=new Set();
  for(const [a,b] of pairs){
    const plan=speech(a),ref=referencePlan(a,b);
    for(const [i,row] of ref.items.entries()){
      if(!row.paired)continue;
      const id=JSON.stringify([row.a.ms,row.a.end,row.a.body,row.b.body]);
      if(seen.has(id))continue;
      seen.add(id);
      for(const c of candidates(plan,i)){
        if(!groups.has(c.key))groups.set(c.key,[]);
        groups.get(c.key).push({f:c.f,cut:c.rest===row.b.body});
      }
    }
  }
  return groups;
}
function vote(rows,c){
  const weights=[2,2,2,2,1,1,1,1];
  const near=rows.map(r=>({cut:r.cut,d:r.f.reduce((s,x,i)=>s+(x===c.f[i]?0:weights[i]),0)}))
    .filter(r=>r.d<=5).sort((a,b)=>a.d-b.d);
  const limit=near.length>5?near[4].d:5;
  let n=0,total=0;
  for(const r of near){
    if(r.d>limit)break;
    total++;if(r.cut)n++;
  }
  return {n,total};
}
function aiPlan(text,groups,terms=[],mode='keep'){
  const plan=speech(text,terms,mode);
  plan.patterns=true;plan.ai=true;
  for(const [i,row] of plan.items.entries()){
    if(row.changed||row.flags.includes('protected')||terms.some(p=>p.some(w=>row.a.body.includes(w))))continue;
    const hits=[];
    for(const c of candidates(plan,i)){
      const {n,total}=vote(groups.get(c.key)||[],c);
      if(n>=2&&n*3>=2*total)hits.push({c,n,total});
    }
    if(hits.length!==1)continue;
    const {c,n,total}=hits[0];
    row.pattern={kind:'knn',from:c.word,to:'',n,total};
    row.flags.push('pattern');
    row.b.body=c.rest;row.changed=true;row.selected=false;
  }
  return plan;
}
module.exports={risks,auditMeaning,learnAI,aiPlan};

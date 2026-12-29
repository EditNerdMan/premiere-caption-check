'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {trainPatterns,dialoguePlan,readStyle,saveStyle}=require('../studio26/delivery.js');
const {textEdits}=require('../studio26/speech.js');
const sub=lines=>lines.map((v,i)=>(i+1)+'\n00:00:0'+i+',000 --> 00:00:0'+(i+1)+',000\n'+v).join('\n\n')+'\n';
const pair=['',' 네'].map(w=>sub(['봄 소풍을 갑니다'+w,'여름 여행을 갑니다'+w]));
const model=trainPatterns([[pair[1],pair[0]]]);
const raw='가 / 다음 장소로 가요 네',next='가 / 지금 출발합니다';
const plan=(a=raw,b=next,m=model,terms=[])=>dialoguePlan(sub([a,b]),m,terms);
test('context suggestions need explicit selection and preserve speaker and time',()=>{
  const p=plan();assert.equal(p.items[0].pattern.kind,'context');
  assert.throws(()=>textEdits(p),/changes/);
  p.items[0].selected=true;
  assert.equal(textEdits(p).text,sub([raw.slice(0,-2),next]));
});
test('speaker, gap, question, numeric, negative and protected cases do not create cuts',()=>{
  for(const p of [plan(raw,'나 / 다음'),plan(raw,next+'?'),plan(raw.replace('가요','안 가요')),plan(raw.replace('다음','3번')),
    plan(raw,next,model,[['장소','장소']]),dialoguePlan(sub([raw,next]).replace('01,000 --> 00:00:02','03,000 --> 00:00:04'),model)])
    assert.ok(!p.items[0].changed);
});
test('profile roundtrip stores no sentences and rejects invalid evidence',()=>{
  const json=saveStyle(model);
  assert.ok(!json.includes('소풍'));assert.ok(plan(raw,next,readStyle(json)).items[0].changed);
  for(const bad of ['{}','null',json.replace('네','임의'),json.replace('"n": 2','"n": 3'),json.repeat(80)])assert.throws(()=>readStyle(bad),/style/);
});
test('single observations and mixed contexts below half do not propose',()=>{
  const a=sub(['오늘 약속이 있어요 네','내일 일정이 있어요 네','오늘 행사가 있어요 네']);
  const m=trainPatterns([[a,a.replace(' 네','')]]);
  assert.equal(plan(raw,next,m).items[0].changed,false);
});

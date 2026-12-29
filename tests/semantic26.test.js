'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {risks,auditMeaning,learnAI,aiPlan}=require('../studio26/semantic');
const {textEdits}=require('../studio26/speech');
const fs=require('node:fs');
const [source,ref,input]=['draft','final','new'].map(k=>fs.readFileSync('examples/ai-'+k+'.srt','utf8'));
const model=learnAI([[source,ref]]);
test('nearest votes need picks and preserve new text and timing',()=>{
  const p=aiPlan(input,model);
  assert.equal(p.items[0].pattern.kind,'knn');
  assert.throws(()=>textEdits(p),/changes/);
  p.items[0].selected=true;
  assert.equal(textEdits(p).text,input.replace(' 네\n','\n'));
  assert.ok(!JSON.stringify([...model]).includes('소풍'));
});
test('keep examples, repeated samples and ambiguous intervals cannot force a cut',()=>{
  const first=s=>s.split('\n\n')[0];
  const pair=[first(source),first(ref)];
  for(const m of [learnAI([pair,pair]),learnAI([[source,source]]),learnAI([[source,ref],[source,source]]),
    learnAI([[source,first(ref)+'\n\n'+ref]])])
    assert.ok(!aiPlan(input,m).items[0].changed);
});
test('numeric, intent, speaker, identity, question and negation warnings',()=>{
  for(const [a,b,k] of [['3명','3일','number'],['가능해요','해요','intent'],['A / 오늘','B / 오늘','speaker'],
    ['바다님','하늘님','identity'],['그래요?','그래요','question'],['안 갑니다','갑니다','negation']])
    assert.ok(risks(a,b).includes(k));
  assert.equal(auditMeaning(source,ref).length,1);
  assert.equal(auditMeaning(source,source).length,0);
});
test('no deletion on protected or risky forms',()=>{
  const s=input.split('\n')[2];
  for(const v of ['지금 안 가요 네','내일 3명 가요 네','선생님 먼저 가요 네','오늘 어디 가요? 네','[대사] 다음 장소로 가요 네'])
    assert.equal(aiPlan(input.replace(s,v),model).items[0].changed,false);
  assert.equal(aiPlan(input,model,[['장소','장소']]).items[0].changed,false);
});
test('26 panel trains, shows risk, predicts, blocks bulk picks and forgets',async()=>{
  const els={},files=[source,ref,input];
  for(const [,id] of fs.readFileSync('studio26/index.html','utf8').matchAll(/ id="([^"]+)"/g))els[id]={};
  const uxp={host:{version:'26.0.2'},storage:{localFileSystem:{getFileForOpening:async()=>({name:'demo.srt',read:async()=>files.shift()})}}};
  require('node:vm').runInNewContext(fs.readFileSync('studio26/main.js','utf8'),{
    require:k=>k==='uxp'?uxp:k==='premierepro'?{}:require('../studio26/'+k),document:{getElementById:id=>els[id]}});
  const click=async(...ids)=>{for(const id of ids)await els[id].onclick();};
  await click('qc','ref','meaning');assert.match(els.status.textContent,/수치/);
  await click('train','load','ai');assert.match(els.item.textContent,/유사 사례/);
  assert.ok(els.selectAll.disabled);
  await click('forget');assert.ok(els.ai.disabled);
});

'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {trainPatterns,patternPlan,compare}=require('../studio26/delivery.js');
const {textEdits}=require('../studio26/speech.js');
const sub=lines=>lines.map((v,i)=>(i+1)+'\n00:00:0'+i+',000 --> 00:00:0'+(i+1)+',000\n'+v).join('\n\n')+'\n';
const pair=(a,b)=>[a,b].map(w=>sub(['오늘 '+w,'내일 '+w]));
const train=(a,b)=>trainPatterns([pair(a,b)]);
const input=sub(['다음 새소식']);
const model=train('새소식','새 소식');
test('word boundaries and position constrain new, unselected spacing edits',()=>{
  const p=patternPlan(sub(['다음 새소식','새소식 안내','다음 새소식은','새소식 새소식']),model);
  assert.deepEqual(p.items.map(r=>r.changed),[true,false,false,false]);
  assert.throws(()=>textEdits(p),/changes/);
  p.items[0].selected=true;
  assert.equal(textEdits(p).text,p.text.replace('다음 새소식','다음 새 소식'));
  assert.equal(compare(input,sub(['다음 새 소식']),[],false,'keep',model).stats.correct,1);
});
test('numbers, negation, names and cuts are hints only',()=>{
  for(const [x,y] of [['A','3'],['안간다','안 간다'],['하늘','바다']]){
    const r=patternPlan(sub(['다음 '+x]),train(x,y)).items[0];
    assert.ok(r.pattern&&!r.changed);
  }
  const cut=trainPatterns([[sub(['오늘 그래요','내일 그래요']),sub(['오늘','내일'])]]);
  assert.equal(patternPlan(sub(['저녁 그래요']),cut).items[0].pattern.safe,false);
});
test('duplicate evidence, ambiguous and shifted intervals cannot train',()=>{
  const one=[sub(['봄 소식지']),sub(['봄 소식 지'])];
  for(const pairs of [[one,one],[[one[0]+'\n'+one[0],one[1]]],[[one[0],one[1]+'\n'+one[1]]],[[one[0],one[1].replace('01,000','01,001')]]])
    assert.equal(trainPatterns(pairs).rules.length,0);
});
test('contradictory uses demote spacing edits and protected content wins',()=>{
  const m=trainPatterns([pair('새소식','새 소식'),[input,input]]);
  assert.equal(m.rules[0].safe,false);
  assert.equal(patternPlan(input,model,[['새소식','새소식']]).items[0].pattern,undefined);
  assert.equal(patternPlan(sub(['[음악] 새소식']),model).items[0].pattern,undefined);
});
test('panel learns, skips bulk selection, accepts a manual pick and clears rules',async()=>{
  const fs=require('node:fs'),els={},files=[...pair('새소식','새 소식'),input];
  for(const [,id] of fs.readFileSync('studio26/index.html','utf8').matchAll(/ id="([^"]+)"/g))els[id]={};
  const uxp={host:{version:'26.0.2'},storage:{localFileSystem:{getFileForOpening:async()=>({name:'demo.srt',read:async()=>files.shift()})}}};
  require('node:vm').runInNewContext(fs.readFileSync('studio26/main.js','utf8'),{
    require:k=>k==='uxp'?uxp:k==='premierepro'?{}:require('../studio26/'+k),document:{getElementById:id=>els[id]}});
  const click=async(...ids)=>{for(const id of ids)await els[id].onclick();};
  await click('qc','ref','train','load','predict','selectAll');
  assert.equal(els.selectAll.disabled,true);
  assert.match(els.item.textContent,/2\/2/);
  assert.equal(els.pick.textContent,'선택');
  await click('pick');assert.equal(els.pick.textContent,'선택 해제');
  await click('forget');assert.ok(els.predict.disabled&&els.pick.disabled);
});

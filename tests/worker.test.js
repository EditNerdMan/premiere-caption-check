'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const {spawnSync}=require('node:child_process');
const {buildWorker}=require('../scripts/build-worker.cjs');
const code=buildWorker();
function worker() {
  const messages=[];
  const self={postMessage:value=>messages.push(structuredClone(value))};
  vm.runInNewContext(code,{self,TextEncoder},{codeGeneration:{strings:false,wasm:false}});
  return data=>{
    self.onmessage({data});
    assert.equal(messages.length,1);
    return messages.shift();
  };
}
const file=name=>'examples/'+name+'.srt';
const load=name=>fs.readFileSync(file(name),'utf8');
test('standalone browser worker builds reproducibly without runtime imports or storage',()=>{
  assert.equal(buildWorker(),code);
  assert.doesNotMatch(code,/\b(require|fetch|importScripts|XMLHttpRequest|WebSocket|indexedDB|localStorage|eval|process|document)\b/);
  assert.equal(spawnSync(process.execPath,['scripts/build-worker.cjs'],{encoding:'utf8'}).stdout,code);
});
for (const [a,b,reviews] of [
  ['groups-original','groups-gap',1],
  ['groups-original','groups-overlap',1],
  ['groups-original','groups-revision',0],
  ['groups-original','groups-duplicate',1],
  ['groups-duplicate','groups-original',1],
  ['groups-original','groups-original',0],
  ['shift-original','shift-edges',1],
  ['shift-original','shift-revision',0],
  ['resegment-original','resegment-revision',0]
]) test('worker and CLI agree: '+a+' to '+b,()=>{
  const run=worker();
  const before=load(a),after=load(b);
  for (const language of ['ko','en']) for (const view of ['all','summary','review']) {
    const context=language+' '+view;
    const msg=run({before,after,language,view});
    const flags=view==='all'?[]:[view==='review'?'--review-only':'--summary'];
    const cli=spawnSync(process.execPath,['scripts/caption-diff.cjs','--report='+language,
      ...flags,file(a),file(b)],{encoding:'utf8'});
    assert.equal(msg.ok,true,context);
    assert.equal(msg.counts.review,reviews,context);
    assert.equal(cli.status,reviews?3:0,context);
    assert.equal(cli.stderr,'',context);
    assert.equal(msg.text+'\n',cli.stdout,context);
    assert.doesNotMatch(JSON.stringify(msg),/Ready|Platform|the gate|출발할|examples\//);
  }
});
test('malformed or oversized requests fail privately and the next request succeeds',()=>{
  const run=worker();
  const input={before:load('groups-original'),after:load('groups-revision'),language:'en'};
  for (const data of [null,{}, {...input,before:'Private'}, {...input,after:'가'.repeat(666667)},
    {...input,language:'other'}, {...input,view:'raw'}, {...input,before:42}])
    assert.deepEqual(run(data),{ok:false});
  assert.equal(run(input).counts.split,1);
});
for(const language of ['en','ko']) test(language+' staged reports match both CLI passes in every view',()=>{
  const run=worker();
  const names=['groups-original','groups-gap','groups-revision'];
  const [before,intermediate,after]=names.map(load);
  for(const view of ['all','review','summary']){
    const result=run({before,intermediate,after,language,view});
    assert.deepEqual(result.stages.map(x=>x.review),[1,0]);
    assert.equal(result.counts,undefined);
    const cli=spawnSync(process.execPath,['scripts/caption-diff.cjs','--stages','--report='+language,
      ...(view==='all'?[]:[view==='review'?'--review-only':'--summary']),...names.map(file)],{encoding:'utf8'});
    assert.equal(cli.status,3);
    assert.equal(cli.stdout,result.text+'\n');
    assert.doesNotMatch(result.text,/Ready|gate|examples|출발할/);
    if(view==='all')assert.match(result.text,/3\. (Stage 2|2단계)/);
    if(view==='review')assert.match(result.text,/No ranges flagged|검토 대상 없음/);
    if(view==='summary')assert.doesNotMatch(result.text,/00:00|#|120 ms/);
  }
  assert.deepEqual(run({before,after,intermediate:'Private',language}),{ok:false});
  assert.deepEqual(run({before,after,intermediate:'a'.repeat(2000001),language}),{ok:false});
  const result=run({before:after,intermediate:before,after:intermediate,language});
  assert.deepEqual(result.stages.map(x=>x.review),[0,1]);
});
test('timeline follows filtered numbering and keeps only timing metadata',()=>{
  const run=worker(),request={language:'en',before:load('groups-original'),
    intermediate:load('groups-gap'),after:load('groups-revision')};
  const full=run({...request,timeline:true});
  assert.equal(full.text,run(request).text);
  assert.deepEqual(full.timeline.map(t=>t.stage),[0,0,1]);
  assert.deepEqual(full.timeline[0].after.gaps,[['00:00:01,000','00:00:01,120',120]]);
  assert.deepEqual(run({...request,timeline:true,view:'review'}).timeline,[full.timeline[0]]);
  assert.doesNotMatch(JSON.stringify(full.timeline),/Open|Ready|gate/);
  assert.equal(run({...request,timeline:true,view:'summary'}).timeline,undefined);
  assert.equal(run(request).timeline,undefined);
});
test('timeline handles identical files and one-sided changes',()=>{
  const run=worker(),before=load('groups-original'),after=before+'\n\n5\n00:00:06,000 --> 00:00:07,000\nExtra\n';
  const send=(a,b)=>run({language:'ko',before:a,after:b,timeline:true}).timeline;
  assert.deepEqual(send(before,before),[]);
  assert.equal(send(before,after)[0].before,null);
  assert.equal(send(after,before)[0].after,null);
});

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

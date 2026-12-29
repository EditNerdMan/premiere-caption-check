'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const fs=require('node:fs'),vm=require('node:vm');
const {host,target}=require('../studio26/host.js');
const {parse,openRows}=require('../studio26/queue.js');
const time=t=>({ticks:String(t)});
function fake(){
  const sequences=[],items=[];
  function seq(guid){
    const s={guid,name:'QA',marks:[],pos:0,getTimebase:()=>String(10160640000),getEndTime:()=>time(8*254016000000),
      getZeroPoint:()=>time(0),getVideoTrackCount:()=>3,getAudioTrackCount:()=>3,getCaptionTrackCount:()=>1,getPlayerPosition:()=>time(s.pos),
      setPlayerPosition:t=>{s.pos=Number(t.ticks);return true;},createCloneAction:()=>()=>seq('copy'+sequences.length)};
    sequences.push(s);
    return s;
  }
  const p={guid:'p',active:seq('source'),getActiveSequence:()=>p.active,getSequences:()=>sequences,
    lockedAccess:fn=>fn(),executeTransaction:fn=>{fn({addAction:a=>a()});return true;},
    getRootItem:()=>({getItems:()=>items}),importFiles:paths=>{items.push({name:'sample.srt',getMediaFilePath:()=>paths[0]});return true;}};
  const pp={Project:{getActiveProject:()=>p},TickTime:{createWithTicks:time},ClipProjectItem:{cast:x=>x},
    Markers:{getMarkers:s=>({getMarkers:()=>s.marks,createAddMarkerAction:(name,type,start)=>()=>s.marks.push({getName:()=>name,getStart:()=>start})})}};
  return {api:host(pp,'26.0.2'),pp,p,items,sequences};
}
test('Studio 26 refuses other hosts and stale sequences before moving or writing',async()=>{
  const {pp,api,p,sequences}=fake();
  for(const v of ['27.0','25.9',undefined])await assert.rejects(host(pp,v).bind(),/version/);
  const link=await api.bind();
  p.active={...p.active,guid:'different'};
  await assert.rejects(api.jump(link,1),/changed/);
  await assert.rejects(api.markCopy(link,[{ms:500,state:'fix'}]),/changed/);
  assert.equal(sequences.length,1);
});
test('eight frame rates round SRT time and reject out-of-range edits',async()=>{
  for(const tb of [10594584000,10584000000,10160640000,8475667200,8467200000,5080320000,4237833600,4233600000]){
    const end=tb*10000;
    for(let n=0;n<10000;n++)assert.equal(target(Math.round(n*tb/254016000),{tb,end}),n*tb);
  }
  const {api,sequences}=fake(),link=await api.bind();
  assert.equal(await api.jump(link,2800),70);
  assert.equal(await api.jump(link,null),0);
  for(const ms of [-1,7999,8000,NaN])await assert.rejects(api.markCopy(link,[{ms,state:'hold'}]),/outside/);
  assert.equal(sequences.length,1);
});
test('queue loads localized review and translate reports; approvals stay off copies',async()=>{
  const review=parse('Caption Review · Team report · All changes · 2\nHeader\n#1 · Stage 1 · Approved · — → 00:00:00,000 – 00:00:00,500\n#2 · 2단계 · 보류 · 00:00:01,000 – 00:00:02,000 → —');
  const qc=parse('Caption Translate QC · 수정 검토 요청 · 1\n17 char/s\nHeader\n00:00:02.800 – 00:00:03.500 | #1 → #2 | 10 char/s | 날짜');
  const queue=openRows(review.concat(qc));
  assert.deepEqual(queue.map(r=>r.ms),[1000,2800]);
  const {api,p}=fake(),result=await api.markCopy(await api.bind(),queue);
  assert.equal(result.count,2);assert.equal(p.active.marks.length,0);
  assert.equal(result.copy.marks.length,2);
  for(const bad of ['broken','Caption Review · 1\nheader','Caption Translate QC · 2\nfoo'])assert.throws(()=>parse(bad));
});
test('root import verifies one new path without relying on item.id and blocks duplicates',async()=>{
  const {api,items}=fake(),link=await api.bind(),file={name:'sample.srt',nativePath:'/qa/sample.srt'};
  await api.bring(link,file);
  await assert.rejects(api.bring(link,file),/duplicate/);
  assert.equal(items.length,1);
});
test('actual panel controls disarm writes when selection or language changes',async()=>{
  const {pp,sequences}=fake(),els={};
  for(const [,id] of fs.readFileSync('studio26/index.html','utf8').matchAll(/ id="([^"]+)"/g))els[id]={};
  const modules={uxp:{host:{version:'26.0.2'},storage:{}},premierepro:pp,'./semantic.js':require('../studio26/semantic.js'),'./delivery.js':require('../studio26/delivery.js'),'./speech.js':require('../studio26/speech.js'),'./repair.js':require('../studio26/repair.js'),'./host.js':require('../studio26/host.js'),'./queue.js':require('../studio26/queue.js')};
  vm.runInNewContext(fs.readFileSync('studio26/main.js','utf8'),{require:k=>modules[k],document:{getElementById:id=>els[id]}});
  const click=async(...ids)=>{for(const id of ids)await els[id].onclick();};
  await click('connect','demo','next','jump');assert.equal(els.status.textContent,'Frame 70');
  await click('copy','lang','confirm');assert.equal(sequences.length,1);
  await click('approve','copy','confirm');assert.equal(sequences[1].marks.length,1);
  await click('confirm');assert.equal(sequences.length,2);
});
test('installed Studio build is reproducible and distinct from other CCX files',()=>{
  const dir=fs.mkdtempSync(require('node:path').join(require('node:os').tmpdir(),'studio26-'));
  require('node:child_process').execFileSync('python3',['-B','scripts/studio26.py',dir]);
  for(const name of ['Caption-Studio-26-0.9.0.ccx','SHA256SUMS']){
    assert.ok(fs.readFileSync(dir+'/'+name).equals(fs.readFileSync('packages/studio26/'+name)));
  }
});
const {pack,restore,scan}=require('../studio26/queue.js');
const fixture='1\n00:00:01,000 --> 00:00:02,000\nAlpha\n\n2\n00:00:07,980 --> 00:00:08,100\nBravo';
test('nonzero sequence origin never shifts relative SRT and cannot change under a bound review',async()=>{
  const {p,api,sequences}=fake();
  p.active.getZeroPoint=()=>time(3600*254016000000);
  const l=await api.bind();
  assert.equal(await api.jump(l,1000),25);
  p.active.getZeroPoint=()=>time(0);
  await assert.rejects(api.markCopy(l,[{ms:1000,state:'hold'}]),/changed/);
  assert.equal(sequences.length,1);
});
test('save and resume decisions without cue text, rejecting changed input or context',async()=>{
  const {api}=fake(),l=await api.bind(),rows=parse(fixture);
  rows[1].state='hold';
  const data=pack(l,rows,1);
  assert.ok(!data.includes('Bravo'));
  const saved=restore(data,l,parse(fixture));
  assert.equal(saved.i,1);
  assert.equal(saved.rows[1].state,'hold');
  assert.equal(pack(l,saved.rows,saved.i),data);
  assert.throws(()=>restore(data,l,parse(fixture.replace('Bravo','Other'))),/mismatch/);
  for(const key of ['pid','sid','tb','zero','end','audio','video','captions'])
    assert.throws(()=>restore(data,{...l,[key]:-1},rows),/mismatch/);
});
test('corrupt session never partially updates decisions',async()=>{
  const {api}=fake(),l=await api.bind(),rows=parse(fixture),data=pack(l,rows,0);
  for(const bad of ['{','null',data.replace('"i":0','"i":2'),data.replace('pending','bad')])
    assert.throws(()=>restore(bad,l,rows),/mismatch/);
  assert.equal(rows[0].state,'pending');
});
test('range scan handles last frame, end overshoot and exact exclusive end',async()=>{
  const {api}=fake(),l=await api.bind();
  assert.deepEqual(scan([{ms:7960,end:8000},{ms:7960,end:8040},{ms:7980},{ms:8000}],l,target),[1,2,3]);
});

'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const {audit,profile,presets,compare,referencePlan,reports,saveReports}=require('../studio26/delivery.js');
const {textEdits}=require('../studio26/speech.js');
function cue(n,text){
  const time=x=>'00:00:'+String(x).padStart(2,'0')+',000';
  return [n+1,time(2*n)+' --> '+time(2*n+2),text].join('\n');
}
const sub=items=>items.map((s,i)=>cue(i,s)).join('\n\n');
test('malformed, reversed, empty, overlapping and concatenated captions block delivery',()=>{
  for(const text of ['1\nbad',cue(0,'x').replace('02,','00,'),cue(0,' '),[cue(0,'a'),cue(0,'b')].join('\n\n'),[cue(0,'a'),cue(1,'b')].join('\n')]){
    assert.equal(audit(text).risk,'STOP');
  }
  const q=audit(sub(['a','b','c'])+'\n\nbroken');
  assert.equal(q.score,75);assert.equal(q.stop,1);assert.equal(q.risk,'STOP');
});
test('presets and strict custom thresholds count each affected cue once',()=>{
  const s=sub(['ok','short\nline']);
  assert.equal(audit(s).score,100);
  assert.equal(audit(s,presets[1]).score,50);
  const p=profile({...presets[0],name:'<unsafe>',width:3,cps:2});
  assert.equal(p.name,'Custom');assert.equal(audit(s,p).review,1);
  for(const v of [{},null,{...p,width:0},{...p,cps:1.2},{...p,min:9000}])assert.throws(()=>profile(v),/profile/);
});
test('exact pairing excludes duplicate, shifted and missing intervals on either side',()=>{
  const a=sub(['A','B','C']),b=sub(['A','B','C','D'])+'\n\n'+cue(1,'copy');
  const s=compare(a,b).stats;
  assert.equal(s.paired,2);assert.equal(s.extraSource,1);assert.equal(s.extraReference,3);
  assert.equal(compare(b,a).stats.paired,2);
  assert.equal(compare(a,b.replace('02,000','02,001')).stats.paired,1);
  assert.equal(s.recall,null);assert.equal(s.precision,null);
});
test('frozen rules are evaluated independently from editorial transfer',()=>{
  const a=sub(['되요','되요','X','할수있다','Z']),b=sub(['돼요','되요','Y','할 수 있어요','Z']);
  const {stats:s,outcomes}=compare(a,b);
  assert.deepEqual(outcomes,['correct','falseAlarm','miss','wrong','same']);
  assert.equal(s.precision,33.33);assert.equal(s.recall,33.33);
  assert.equal(s.falseAlarmRate,50);assert.equal(s.missRate,66.67);
  const plan=referencePlan(a,b);assert.ok(plan.items.every(x=>!x.selected));
  for(const item of plan.items)item.selected=item.changed;
  assert.equal(textEdits(plan).text,b+'\n');
});
test('reference transfer does not invent edits on unfamiliar timings',()=>{
  const plan=referencePlan(sub(['a','b','c']),[cue(0,'x'),cue(1,'y'),cue(1,'z')].join('\n\n'));
  for(const item of plan.items)item.selected=item.changed;
  assert.equal(textEdits(plan).text,sub(['x','b','c'])+'\n');
});
test('reports omit dialogue, custom labels and glossary, verify both output files',async()=>{
  const a=cue(0,'=danger()<script>비공개'),q=audit(a,{...presets[0],name:'secret'},cue(0,'sensitive'));
  const saved={};
  await saveReports(q,{createFile:async(name,o)=>{
    assert.equal(o.overwrite,false);return {write:async x=>{saved[name]=x;},read:async()=>saved[name].replace(/^\uFEFF/,'')};
  }},13);
  assert.equal(Object.keys(saved).length,2);
  for(const data of Object.values(reports(q)))assert.doesNotMatch(data,/danger|비공개|script|secret|sensitive/);
});
test('panel confirmation is disarmed on other actions, bulk selection is reversible',async()=>{
  const els={},files=[sub(['a','b']),sub(['x','y'])];
  for(const [,id] of fs.readFileSync('studio26/index.html','utf8').matchAll(/ id="([^"]+)"/g))els[id]={};
  const ux={host:{version:'26.0.2'},storage:{localFileSystem:{getFileForOpening:async()=>({name:'test',read:async()=>files.shift()})}}};
  vm.runInNewContext(fs.readFileSync('studio26/main.js','utf8'),{require:k=>k==='uxp'?ux:k==='premierepro'?{}:require('../studio26/'+k),document:{getElementById:id=>els[id]}});
  const click=async(...ids)=>{for(const id of ids)await els[id].onclick();};
  await click('qc','ref','transfer','lang','confirm');
  assert.match(els.item.textContent,/Open/);
  await click('transfer','confirm','pick','selectAll','next');
  assert.equal(els.pick.textContent,'Unpick');
  await click('undoAll');assert.equal(els.pick.textContent,'Pick');
  await click('prev');assert.equal(els.pick.textContent,'Unpick');
  await click('preset');assert.equal(els.transfer.disabled,true);
});

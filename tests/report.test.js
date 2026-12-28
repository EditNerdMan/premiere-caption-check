'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {spawnSync}=require('node:child_process');
const {diff}=require('../scripts/align.cjs');
const {renderReport}=require('../scripts/report.cjs');
function run(lang,a,b,...flags) {
  const r=spawnSync(process.execPath,['scripts/caption-diff.cjs','--report='+lang,...flags,
    'examples/'+a+'.srt','examples/'+b+'.srt'],{encoding:'utf8'});
  assert.doesNotMatch(r.stdout+r.stderr,/undefined|NaN|Platform|Ready|First bell|examples\//);
  return r;
}
test('Korean review keeps overall counts and separates trim from export shift',()=>{
  const r=run('ko','shift-original','shift-edges','--review-only');
  assert.equal(r.status,3);
  assert.match(r.stdout,/시간 5 .*검토 구간 1/);
  assert.match(r.stdout,/수정본 #4–5 · 00:00:36,100/);
  assert.match(r.stdout,/이동 제외 시작 \/ 종료 \+100 ms \/ -200 ms/);
  assert.doesNotMatch(r.stdout,/원본 #1/);
});
test('English review details include internal gaps, overlaps and duplicates',()=>{
  for (const [a,b,label] of [
    ['groups-original','groups-gap','Gap #1 → #2'],
    ['groups-original','groups-overlap','Overlap 00:00:00,880'],
    ['groups-duplicate','groups-original','Original × 2 · #2, #3']
  ]) {
    const r=run('en',a,b);
    assert.equal(r.status,3);
    assert.ok(r.stdout.includes(label));
  }
});
test('summary, no changes, and no review cases remain distinct',()=>{
  const r=run('en','groups-original','groups-revision','--summary');
  assert.equal(r.status,0);
  assert.match(r.stdout,/Split 1 · Merge 1/);
  assert.doesNotMatch(r.stdout,/Original #/);
  assert.match(run('en','groups-original','groups-original').stdout,/No changes/);
  assert.match(run('ko','groups-original','groups-revision','--review-only').stdout,/검토 대상 없음/);
  assert.match(run('ko','resegment-original','resegment-revision').stdout,/1\. 재분할/);
});
test('invalid input or conflicting languages produce no report',()=>{
  for (const flags of [[],['--report=en']]) {
    const r=run('ko','missing','groups-original',...flags);
    assert.equal(r.status,2);
    assert.equal(r.stdout,'');
  }
});
test('large unresolved cases supply guidance without including text',()=>{
  const repeat=text=>Array(501).fill('00:00:00,000 --> 00:00:01,000\n'+text).join('\n\n');
  const report=diff(repeat('Private A'),repeat('Private B'),{times:true,groups:true});
  const en=renderReport(report,'en');
  assert.match(en,/Compare shorter sections/);
  assert.doesNotMatch(en,/Private/);
  assert.match(renderReport(report,'ko'),/비교 범위 초과 1/);
});

test('heavy recut guidance survives review-only and summary without changing counts',()=>{
  const sample={before:125,after:75,counts:{added:0,removed:50,review:0},reviewReasons:{},changes:[]};
  const snapshot=JSON.stringify(sample);
  assert.match(renderReport(sample,'en',true),/Large edit possible[\s\S]*No ranges flagged/);
  assert.match(renderReport({...sample,changes:undefined},'ko'),/대규모 편집 가능성/);
  assert.doesNotMatch(renderReport({...sample,before:126,after:76},'en'),/Large edit/);
  assert.doesNotMatch(renderReport({...sample,before:100,after:51,counts:{added:0,removed:49}},'ko'),/대규모 편집/);
  assert.equal(JSON.stringify(sample),snapshot);
});

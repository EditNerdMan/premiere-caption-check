const test=require('node:test'), a=require('node:assert/strict');
const {spawnSync}=require('node:child_process');
const run=(...args)=>spawnSync(process.execPath,['scripts/caption-check.cjs','--json',...args],{encoding:'utf8'});
const before='examples/before-en.srt',after='examples/after-en.srt';
test('English demo has a 200 ms collision and a speed flag',()=>{
 const result=run(before,after);
 a.equal(result.status,1);
 const [x,y]=JSON.parse(result.stdout);
 a.deepEqual([x.flagged,y.flagged],[2,0]);
 a.equal(x.findings[0].end-x.findings[1].start,200);
 a.equal(x.findings[1].speed,22);
 a.ok(!result.stdout.includes('First light'));
});
test('bad input leaves later results available',()=>{
 const r=run('missing.srt',after);
 a.equal(r.status,2);
 a.equal(JSON.parse(r.stdout)[1].flagged,0);
});
test('limits and exit codes',()=>{
 a.equal(run(after).status,0);
 a.equal(run('--limit','10',after).status,1);
 a.equal(run('--limit','81',after).status,2);
 a.equal(run().status,2);
});
test('summary omits paths and cue details even on file errors',()=>{
 const r=run('--summary',before,'private-customer.srt',after);
 a.equal(r.status,2);
 a.doesNotMatch(r.stdout+r.stderr,/examples|private-customer|Daybreak|start|end|findings/);
 const [x,y,z]=JSON.parse(r.stdout);
 a.deepEqual(x,{file:'Input 1',limit:12,cues:3,flagged:2,counts:{overlap:2,fast:1}});
 a.equal(y.file,'Input 2');a.ok(y.error);
 a.deepEqual(z.counts,{});
});
test('text summary is safe for sample feedback',()=>{
 const r=spawnSync(process.execPath,['scripts/caption-check.cjs','--summary',before],{encoding:'utf8'});
 a.equal(r.status,1);a.match(r.stdout,/overlap 2/);a.doesNotMatch(r.stdout,/before-en|#1/);
});

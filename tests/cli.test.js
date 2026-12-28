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

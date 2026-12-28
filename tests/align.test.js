const {test}=require('node:test');
const assert=require('node:assert/strict');
const {diff}=require('../scripts/align.cjs');
const {spawnSync}=require('node:child_process');
const time=s=>new Date(s*1000).toISOString().slice(11,23).replace('.',',');
const cue=(s,t='Yes')=>time(s)+' --> '+time(s+1)+'\n'+t;
const srt=rows=>rows.map((r,i)=>(i+1)+'\n'+r).join('\n\n');
const run=Array.from({length:600},(_,i)=>cue(2*i));
test('one deletion inside a long repeated exchange and its inverse',()=>{
 const cut=run.filter((_,i)=>i!==315);
 const r=diff(srt(run),srt(cut));
 assert.equal(r.counts.unchanged,599);
 assert.deepEqual(r.changes,[{type:'removed',before:316,after:null}]);
 assert.deepEqual(diff(srt(cut),srt(run)).changes,[{type:'added',before:null,after:316}]);
});
test('translation plus an inserted repeated line preserves original millisecond deltas',()=>{
 const lines=d=>[cue(d,'Start'),cue(d+2,'A'),...run.map((_,i)=>cue(4+d+2*i)),cue(1210+d,'End')];
 const b=lines(30);
 b.splice(4,0,cue(37));
 const r=diff(srt(lines(0)),srt(b));
 assert.equal(r.counts.timing,603);
 assert.deepEqual(r.changes[4],{type:'added',before:null,after:5});
 assert.equal(r.changes[5].startMs,30000);
 assert.equal(r.changes[5].before,5);
 assert.equal(r.changes[5].after,6);
 assert.equal(diff(srt(b),srt(lines(0))).changes[5].endMs,-30000);
});
test('a local rewrite retains global cue positions after two insertions',()=>{
 const a=[cue(1,'A'),cue(3,'B'),cue(6,'C')];
 const b=[cue(0),a[0],cue(2),cue(3,'New B'),a[2]];
 const r=diff(srt(a),srt(b));
 assert.deepEqual(r.changes[2],{type:'text',before:2,after:4,startMs:0,endMs:0});
 assert.ok(!JSON.stringify(r).includes('New B'));
});
test('ambiguous long exchange returns a correctly numbered review range',()=>{
 const a=[cue(0,'A'),...run, cue(1400,'End')];
 const b=[cue(0,'A'),...run.map((_,i)=>cue(2*i,'Other')),cue(1400,'End')];
 assert.deepEqual(diff(srt(a),srt(b)).changes,[{type:'review',before:2,beforeEnd:601,after:2,afterEnd:601}]);
});
test('no fabricated identity for duplicate timestamps or contradictory offsets',()=>{
 const x=Array(501).fill(cue(1)),y=Array(502).fill(cue(1));
 assert.equal(diff(srt(x),srt(y)).counts.review,1);
 const head=[cue(1,'intro'),cue(3,'second'),cue(5,'third'),cue(7,'fourth')];
 const shifted=[cue(31,'intro'),cue(33,'second'),cue(35,'third'),cue(9,'fourth')];
 assert.equal(diff(srt([...head,...run]),srt([...shifted,...run.map((_,i)=>cue(30+2*i+1))])).counts.review,1);
});
test('CLI summary does not contain paths, text or timestamps',()=>{
 const r=spawnSync(process.execPath,['scripts/caption-diff.cjs','--summary','examples/before-en.srt','examples/after-en.srt'],{encoding:'utf8'});
 assert.equal(r.status,0);assert.equal(JSON.parse(r.stdout).counts.timing,1);
 assert.doesNotMatch(r.stdout,/\.srt|changes|Daybreak|startMs/);
});
test('10k Korean repetitions with one deletion retain the final cue',()=>{
 const a=Array.from({length:10000},(_,i)=>cue(2*i,'네'));
 const b=a.slice();b.splice(9998,1);
 const r=diff(srt(a),srt(b).normalize('NFD').replaceAll('\n','\r\n'));
 assert.equal(r.counts.unchanged,9999);
 assert.deepEqual(r.changes,[{type:'removed',before:9999,after:null}]);
});

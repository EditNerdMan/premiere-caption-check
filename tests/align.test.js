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
test('rewritten lines after a global shift preserve timing and text together',()=>{
 const before=srt([cue(1,'A'),cue(3,'B'),cue(5,'Old'),cue(7,'C')]);
 const after=srt([cue(31,'A'),cue(33,'B'),cue(35,'New'),cue(37,'C')]);
 for(const [a,b,ms] of [[before,after,30000],[after,before,-30000]]) {
  const r=diff(a,b);
  assert.equal(r.counts.both,1);
  assert.equal(r.counts.added+r.counts.removed,0);
  assert.deepEqual(r.changes[2],{type:'both',before:3,after:3,startMs:ms,endMs:ms});
 }
});
test('coincident duplicate replies with one missing cannot be assigned to an individual',()=>{
 const x=cue(5,'Yes');
 for(const [a,b] of [[[x,x],[x]],[[x],[x,x]]]){
  const r=diff(srt([cue(0,'A'),...a,cue(9,'B')]),srt([cue(0,'A'),...b,cue(9,'B')]));
  assert.equal(r.counts.unchanged,2);
  assert.equal(r.counts.removed+r.counts.added,0);
  assert.deepEqual(r.changes,[{type:'review',before:2,beforeEnd:a.length+1,after:2,afterEnd:b.length+1}]);
 }
});
test('matching duplicate blocks are still unchanged',()=>{
 const text=srt([cue(5),cue(5)]);
 assert.equal(diff(text,text).counts.unchanged,2);
});
test('no anchor and indistinguishable duplicates also request review',()=>{
 const r=diff(srt([cue(5),cue(5)]),srt([cue(5)]));
 assert.equal(r.counts.review,1);
});
test('an unrelated insertion in a shifted export stays separate',()=>{
 const a=srt([cue(1,'A'),cue(3,'B'),cue(5,'Old'),cue(7,'C')]);
 const b=srt([cue(31,'A'),cue(33,'B'),cue(36,'Different'),cue(37,'C')]);
 const r=diff(a,b);
 assert.equal(r.counts.both,0);
 assert.deepEqual([r.counts.removed,r.counts.added],[1,1]);
});
test('consecutive rewrites with a common offset preserve their individual positions',()=>{
 const a=['A','B','Old 1','Old 2','C'].map((t,i)=>cue(i*2,t));
 const b=['A','B','New 1','New 2','C'].map((t,i)=>cue(i*2+10,t));
 const r=diff(srt(a),srt(b));
 assert.deepEqual(r.changes.filter(v=>v.type==='both').map(v=>[v.before,v.after,v.startMs]),[[3,3,10000],[4,4,10000]]);
});

const span=(start,end,text)=>time(start)+' --> '+time(end)+'\n'+text;
function shiftedWindow(x,y) {
 const frame=(delta,rows)=>srt([cue(delta,'A'),cue(delta+2,'B'),...rows,cue(delta+20,'C')]);
 return [frame(0,x),frame(30,y)];
}
test('a trimmed endpoint survives the global offset in both directions',()=>{
 const [a,b]=shiftedWindow([cue(6,'Old')],[span(36,36.8,'New')]);
 for(const [first,last,sign] of [[a,b,1],[b,a,-1]]) {
  const r=diff(first,last);
  assert.deepEqual(r.changes[2],{type:'both',before:3,after:3,startMs:sign*30000,endMs:sign*29800});
 }
});
test('an insertion between two shifted rewrites preserves the two boundaries',()=>{
 const [a,b]=shiftedWindow([cue(6,'Old'),cue(11,'Old 2')],
  [span(36.2,37,'New'),cue(39,'Extra'),span(41,42.1,'New 2')]);
 const r=diff(a,b);
 assert.equal(r.counts.both,2);
 assert.equal(r.counts.added,1);
 assert.equal(r.counts.removed,0);
 assert.deepEqual(r.changes.slice(2,5),[
  {type:'both',before:3,after:3,startMs:30200,endMs:30000},
  {type:'added',before:null,after:4},
  {type:'both',before:4,after:5,startMs:30000,endMs:30100}]);
 assert.deepEqual(diff(b,a).changes[3],{type:'removed',before:4,after:null});
});
test('weak or competing timing evidence does not force a rewrite',()=>{
 for(const y of [[span(36,36.7,'Short')],[span(36.1,37.1,'Nearby')],
                 [span(36,36.9,'A1'),span(36,37.1,'A2')]]) {
  const r=diff(...shiftedWindow([cue(6,'Old')],y));
  assert.equal(r.counts.both,0);
 }
});
test('a small absolute trim is not enough for a short cue',()=>{
 const r=diff(...shiftedWindow([span(6,6.2,'Old')],[span(36,36.1,'New')]));
 assert.equal(r.counts.both,0);
});
test('without three votes a coincidental boundary match is insufficient',()=>{
 const a=srt([cue(0,'A'),cue(2,'B'),cue(6,'Old')]);
 const b=srt([cue(30,'A'),cue(32,'B'),span(36,36.9,'New')]);
 assert.equal(diff(a,b).counts.both,0);
});
test('competing overlaps disqualify a match even when one end is exact',()=>{
 const r=diff(...shiftedWindow([cue(6,'Old')],[span(36,36.9,'New'),span(36.9,37.2,'Extra')]));
 assert.equal(r.counts.both,0);
});
test('timing offsets retain their true signs across the trim threshold',()=>{
 for(let ms=0;ms<=260;ms+=10) {
  const [a,b]=shiftedWindow([cue(6,'Old')],[span(36,37+ms/1000,'New')]);
  for(const [first,last,sign] of [[a,b,1],[b,a,-1]]) {
   const r=diff(first,last);
   assert.equal(r.counts.both,ms<=250?1:0);
   if(ms<=250) assert.equal(r.changes[2].endMs,sign*(30000+ms));
  }
 }
});

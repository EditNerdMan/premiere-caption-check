'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {spawnSync}=require('node:child_process');
const {readFileSync}=require('node:fs');
const {diff}=require('../scripts/align.cjs');
const load=name=>readFileSync('examples/'+name+'.srt','utf8');
const run=(...args)=>spawnSync(process.execPath,['scripts/caption-diff.cjs',...args,
  'examples/groups-original.srt','examples/groups-gap.srt'],{encoding:'utf8'});

test('review-only locates both sides of a gap without printing dialogue',()=>{
  const r=run('--times','--review-only');
  assert.equal(r.status,3);
  assert.doesNotMatch(r.stdout+r.stderr,/Open|gate|examples|\.srt/);
  const report=JSON.parse(r.stdout);
  assert.equal(report.changes.length,1);
  const [row]=report.changes;
  assert.deepEqual(row.beforeTime,{start:'00:00:00,000',end:'00:00:02,000'});
  assert.deepEqual(row.afterTime,{...row.beforeTime,gaps:[
    {afterCue:1,start:'00:00:01,000',end:'00:00:01,120',durationMs:120}
  ]});
  assert.equal(row.reason,'internal_gap');
  assert.equal(run('--summary','--groups','--times').stdout,run('--groups','--summary').stdout);
});

test('absolute times do not change signed deltas or invent missing sides',()=>{
  const a=load('shift-original'), b=load('shift-revision');
  const plain=diff(a,b), timed=diff(a,b,{times:true});
  assert.deepEqual(timed.changes.map(({beforeTime,afterTime,...row})=>row),plain.changes);
  const edited=timed.changes.find(r=>r.type==='both');
  assert.equal(edited.endMs,29800);
  assert.equal(edited.afterTime.end,'00:00:36,800');
  const added=timed.changes.find(r=>r.type==='added');
  assert.equal(added.beforeTime,null);
  assert.deepEqual(added.afterTime,{start:'00:00:38,000',end:'00:00:39,000'});
  const removed=diff(b,a,{times:true}).changes.find(r=>r.type==='removed');
  assert.equal(removed.afterTime,null);
  assert.deepEqual(removed.beforeTime,added.afterTime);
});

test('out-of-order overlapping review ranges use actual extrema beyond 99 hours',()=>{
  const a='100:00:00,000 --> 100:00:04,000\nOne two three';
  const b=['100:00:02,000 --> 100:00:03,000\nOne',
    '099:59:59,999 --> 100:00:05,001\ntwo',
    '100:00:03,000 --> 100:00:04,000\nthree'].join('\n\n');
  const [row]=diff(a,b,{groups:true,times:true}).changes;
  assert.equal(row.reason,'timeline_order_or_overlap');
  assert.deepEqual(row.afterTime,{start:'99:59:59,999',end:'100:00:05,001'});
});

test('reordering fallback still uses absolute positions',()=>{
  const x='00:00:01,000 --> 00:00:02,000\nX';
  const y='00:00:02,000 --> 00:00:03,000\nY';
  const r=diff(x+'\n\n'+y,y+'\n\n'+x,{times:true});
  assert.ok(r.changes.length>0);
  for(const c of r.changes) {
    assert.equal(c.beforeTime?.start,c.before ? [null,'00:00:01,000','00:00:02,000'][c.before] : undefined);
    assert.equal(c.afterTime?.start,c.after ? [null,'00:00:02,000','00:00:01,000'][c.after] : undefined);
  }
});

test('multiple gaps use one-based absolute cue positions in the original',()=>{
  const intro='00:00:00,000 --> 00:00:01,000\nStart\n\n';
  const a=intro+['00:00:01,000 --> 00:00:02,000\nOne',
    '00:00:02,050 --> 00:00:03,000\ntwo',
    '00:00:03,250 --> 00:00:04,000\nthree'].join('\n\n');
  const b=intro+'00:00:01,000 --> 00:00:04,000\nOne two three';
  const [row]=diff(a,b,{groups:true,times:true}).changes;
  assert.deepEqual(row.beforeTime.gaps.map(g=>[g.afterCue,g.durationMs]),[[2,50],[3,250]]);
  assert.ok(!('gaps' in row.afterTime));
});

const line=(start,end,text)=>'00:00:0'+start+',000 --> 00:00:0'+end+',000\n'+text;
const first='Private',second='reply';
const whole=line(3,6,first+' '+second);
const parts=[line(3,4,first),line(4,6,second)].join('\n\n');
const check=(a,b)=>diff(a,b,{groups:true,times:true}).changes[0];

test('a long earlier cue crossing the group is identified on both sides',()=>{
  const lead=[line(0,5,'long'),line(1,2,'short'),''].join('\n\n');
  const row=check(lead+whole,lead+parts);
  assert.deepEqual(row.beforeConflict,{kind:'overlap',cues:[1,3],
    start:'00:00:03,000',end:'00:00:05,000',durationMs:2000});
  assert.deepEqual(row.afterConflict,{kind:'overlap',cues:[1,3],
    start:'00:00:03,000',end:'00:00:04,000',durationMs:1000});
  assert.doesNotMatch(JSON.stringify(row),/Private|reply|long|short/);
  assert.ok(!('beforeConflict' in diff(lead+whole,lead+parts,{groups:true}).changes[0]));
});

test('a following overlap points to the actual outside cue',()=>{
  const tail='\n\n'+line(5,7,'next');
  const row=check(whole+tail,parts+tail);
  assert.deepEqual(row.beforeConflict.cues,[1,2]);
  assert.deepEqual(row.afterConflict.cues,[2,3]);
  assert.equal(row.afterConflict.durationMs,1000);
});

test('unrelated overlap is omitted on the unaffected side',()=>{
  const lead=[line(0,2,'a'),line(1,3,'b'),''].join('\n\n');
  const overlapping=[line(3,5,first),line(4,6,second)].join('\n\n');
  const row=check(lead+whole,lead+overlapping);
  assert.ok(!('beforeConflict' in row));
  assert.deepEqual(row.afterConflict.cues,[3,4]);
  assert.equal(row.afterConflict.start,'00:00:04,000');
});

test('first reversed start is reported even outside the blocked range',()=>{
  const tail=['',line(8,9,'late'),line(6,7,'early')].join('\n\n');
  const row=check(whole+tail,parts+tail);
  assert.deepEqual(row.beforeConflict,{kind:'order',cues:[2,3],
    previousStart:'00:00:08,000',currentStart:'00:00:06,000'});
  assert.deepEqual(row.afterConflict.cues,[3,4]);
});

test('duplicate reviews list all mismatched copies without choosing a deletion',()=>{
  const intro=line(0,1,'Intro');
  const x=line(2,3,'Private A'), y=line(2,3,'Private B'), z=line(2,3,'Balanced');
  const a=[intro,x,y,x,z,z].join('\n\n');
  const b=[intro,y,x,y,z,z].join('\n\n');
  const row=check(a,b);
  const side=cues=>({cues,count:cues.length,start:'00:00:02,000',end:'00:00:03,000'});
  assert.deepEqual(row.duplicates,[
    {before:side([2,4]),after:side([3])},
    {before:side([3]),after:side([2,4])}
  ]);
  assert.equal(row.reason,'duplicate_timing');
  assert.doesNotMatch(JSON.stringify(row),/Private|Balanced/);
  for(const options of [{},{times:true},{groups:true}]) {
    assert.ok(!('duplicates' in diff(a,b,options).changes[0]));
  }
});

test('duplicate timestamps keep both export origins and absolute positions',()=>{
  const header=[line(0,1,'Intro'),line(1,2,'Middle'),line(2,3,'End')];
  const x=line(4,5,'반복');
  const a=[...header,x,x,x].join('\n\n');
  const b=[...header,x].join('\n\n').replaceAll('00:00:0','00:00:3').normalize('NFD');
  const r=diff(a,b,{groups:true,times:true});
  assert.equal(r.counts.review,1);
  assert.equal(r.counts.removed,0);
  const [d]=r.changes.at(-1).duplicates;
  assert.deepEqual(d.before,{cues:[4,5,6],count:3,start:'00:00:04,000',end:'00:00:05,000'});
  assert.deepEqual(d.after,{cues:[4],count:1,start:'00:00:34,000',end:'00:00:35,000'});
  assert.deepEqual(diff(b,a,{groups:true,times:true}).changes.at(-1).duplicates,
    [{before:d.after,after:d.before}]);
});

test('outer timing separates an export shift from a trim in either direction',()=>{
  const a=load('shift-original'), b=load('shift-edges');
  for (const [x,y,sign] of [[a,b,1],[b,a,-1]]) {
    const r=diff(x,y,{groups:true,times:true});
    assert.equal(r.counts.review,1);
    const row=r.changes.find(c=>c.type==='review');
    assert.equal(row.reason,'outer_timing');
    assert.deepEqual(row.edges,{
      startMs:sign*30100,endMs:sign*29800,offsetMs:sign*30000,
      residualStartMs:sign*100,residualEndMs:sign*(-200),durationChangeMs:sign*(-300)
    });
    assert.ok(r.changes.filter(c=>c!==row).every(c=>!('edges' in c)));
    assert.ok(diff(x,y,{groups:true}).changes.every(c=>!('edges' in c)));
    assert.doesNotMatch(JSON.stringify(r),/Platform|Doors closing/);
  }
});

test('equal movement without enough anchors does not imply a global shift',()=>{
  const a='00:00:01,000 --> 00:00:03,000\nOne two';
  const b='00:00:02,000 --> 00:00:03,000\nOne\n\n00:00:03,000 --> 00:00:04,000\ntwo';
  assert.deepEqual(check(a,b).edges,{startMs:1000,endMs:1000,offsetMs:0,
    residualStartMs:1000,residualEndMs:1000,durationChangeMs:0});
});

test('resegmentation can have both an outer trim and an internal gap',()=>{
  const a=[line(1,3,'One two'),line(3,6,'three')].join('\n\n');
  const b=[line(1,2,'One'),line(3,5,'two three')].join('\n\n');
  const row=check(a,b);
  assert.equal(row.reason,'outer_timing');
  assert.equal(row.edges.residualStartMs,0);
  assert.equal(row.edges.residualEndMs,-1000);
  assert.equal(row.afterTime.gaps[0].durationMs,1000);
});

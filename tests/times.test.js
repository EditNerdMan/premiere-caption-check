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

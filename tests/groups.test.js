'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {spawnSync}=require('node:child_process');
const {diff}=require('../scripts/align.cjs');
const compare=(a,b)=>diff(a,b,{groups:true});
const cue=(a,b,t)=>'00:00:'+String(a).padStart(2,'0')+',000 --> 00:00:'+String(b).padStart(2,'0')+',000\n'+t;
const join=(...rows)=>rows.join('\n\n');
const whole=cue(0,3,'출발할\n시간입니다');
const parts=join(cue(0,1,'출발할'),cue(1,3,'시간입니다'));
test('one Korean split and its inverse preserve inclusive positions and privacy',()=>{
  const r=compare(whole,parts.normalize('NFD'));
  assert.deepEqual(r.changes,[{type:'split',before:1,beforeEnd:1,after:1,afterEnd:2,startMs:0,endMs:0}]);
  assert.equal(compare(parts,whole).counts.merge,1);
  assert.equal('split' in diff(whole,parts).counts,false);
  assert.doesNotMatch(JSON.stringify(r), /출발/);
});
test('a gap, overlap or changed outer edge needs review',()=>{
  for(const pair of [[1,2,3],[2,1,3],[1,1,4]]) {
    const [a,b,c]=pair;
    const x=join(cue(0,a,'출발할'),cue(b,c,'시간입니다'));
    for(const r of [compare(whole,x),compare(x,whole)]) {
      assert.equal(r.counts.review,1);
      assert.equal(r.counts.split+r.counts.merge,0);
      assert.equal(r.changes.length,1);
    }
  }
});
test('word boundaries and punctuation are significant',()=>{
  for(const altered of [cue(0,3,'출발할시간입니다'),whole+'!']) {
    const r=compare(altered,parts);
    assert.equal(r.counts.split,0);
    assert.equal(r.counts.merge,0);
  }
});
test('group timing retains signed export offset',()=>{
  const anchors=s=>[1,2,3].map(i=>cue(s+i+3,s+i+4,'anchor '+i));
  const a=join(whole,...anchors(0));
  const b=join(cue(30,31,'출발할'),cue(31,33,'시간입니다'),...anchors(30));
  assert.equal(compare(a,b).changes[0].type,'split');
  assert.equal(compare(a,b).changes[0].endMs,30000);
  assert.equal(compare(b,a).changes[0].startMs,-30000);
});
test('CLI counts both operations across an anchor and supports either flag order',()=>{
  for(const args of [['--groups'],['--summary','--groups'],['--groups','--summary']]) {
    const result=spawnSync(process.execPath,['scripts/caption-diff.cjs',...args,
      'examples/groups-original.srt','examples/groups-revision.srt'],{encoding:'utf8'});
    assert.equal(result.status,0);
    const r=JSON.parse(result.stdout);
    assert.deepEqual([r.counts.split,r.counts.merge,r.counts.unchanged],[1,1,1]);
    assert.equal('changes' in r,args.length===1);
    assert.doesNotMatch(result.stdout,/Open|출발|groups-original/);
  }
});

test('adjacent split and merge without an unchanged cue between them',()=>{
  const read=side=>require('node:fs').readFileSync('examples/groups-'+side+'.srt','utf8')
    .trim().split(/\r?\n\r?\n/).filter(block=>!block.includes('Ready')).join('\n\n');
  const a=read('original'),b=read('revision');
  const positions=r=>r.changes.map(c=>[c.type,c.before,c.beforeEnd,c.after,c.afterEnd]);
  assert.deepEqual(positions(compare(a,b)),[['split',1,1,1,2],['merge',2,3,3,3]]);
  assert.deepEqual(positions(compare(b,a)),[['merge',1,2,1,1],['split',3,3,2,3]]);
  assert.equal(diff(a,b).counts.added,1);
});
test('repeated adjacent groups keep export offsets and surrounding edits',()=>{
  const anchors=s=>[1,2,3].map(k=>cue(k+s,k+s+1,'title '+k));
  const a=join(...anchors(0),cue(4,5,'Old'),cue(5,7,'Yes Yes'),cue(7,9,'Yes Yes'));
  const b=join(...anchors(30),cue(34,35,'New'),...[35,36,37,38].map(k=>cue(k,k+1,'Yes')),cue(39,40,'End'));
  const r=compare(a,b);
  assert.deepEqual(r.changes.slice(3).map(c=>[c.type,c.before,c.after,c.startMs]),[
    ['both',4,4,30000],['split',5,5,30000],['split',6,7,30000],['added',null,9,undefined]]);
  const back=compare(b,a);
  assert.equal(back.counts.merge,2);
  assert.equal(back.counts.removed,1);
  assert.equal(back.changes[5].endMs,-30000);
});
test('internal gap is reviewed separately from the next clean group',()=>{
  const a=join(whole,cue(3,5,'A B'));
  const b=join(cue(0,1,'출발할'),cue(2,3,'시간입니다'),cue(3,4,'A'),cue(4,5,'B'));
  assert.deepEqual(compare(a,b).changes.map(c=>[c.type,c.before,c.afterEnd]),[
    ['review',1,2],['split',2,4]]);
});

test('the cue limit supports 5,000 consecutive identical splits',()=>{
  const time=n=>new Date(n*1000).toISOString().slice(11,23).replace('.',',');
  const line=(n,d,t)=>time(n)+' --> '+time(n+d)+'\n'+t;
  const a=Array.from({length:5000},(_,i)=>line(2*i,2,'Yes Yes')).join('\n\n');
  const b=Array.from({length:10000},(_,i)=>line(i,1,'Yes')).join('\n\n');
  const r=compare(a,b);
  assert.equal(r.counts.split,5000);
  assert.equal(r.changes.length,5000);
  assert.equal(r.changes.at(-1).afterEnd,10000);
});

test('review causes are counted once and default reports stay compatible',()=>{
  const repeat=cue(0,1,'Yes');
  const cases=[
    [whole,join(cue(0,1,'출발할'),cue(2,3,'시간입니다')),'internal_gap'],
    [whole,join(cue(0,1,'출발할'),cue(1,4,'시간입니다')),'outer_timing'],
    [whole,join(cue(0,2,'출발할'),cue(1,3,'시간입니다')),'timeline_order_or_overlap'],
    [join(repeat,repeat),repeat,'duplicate_timing'],
    [Array(501).fill(repeat).join('\n\n'),Array(501).fill(cue(1,2,'No')).join('\n\n'),'alignment_limit']
  ];
  for(const [a,b,reason] of cases) {
    for(const r of [compare(a,b),compare(b,a)]) {
      assert.deepEqual(r.reviewReasons,{[reason]:1});
      assert.equal(r.changes[0].reason,reason);
    }
  }
  const plain=diff(join(repeat,repeat),repeat);
  assert.ok(!('reviewReasons' in plain));
  assert.ok(!('reason' in plain.changes[0]));
});

test('review-only filters detail, preserves totals and exit 3, and hides private text',t=>{
  const fs=require('node:fs'),path=require('node:path');
  const dir=fs.mkdtempSync(path.join(require('node:os').tmpdir(),'group-review-'));
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  const files=['a.srt','b.srt'].map(f=>path.join(dir,f));
  fs.writeFileSync(files[0],join(whole,cue(3,5,'Private line')));
  fs.writeFileSync(files[1],join(cue(0,1,'출발할'),cue(2,3,'시간입니다'),cue(3,4,'Private'),cue(4,5,'line')));
  for(const extra of [[],['--summary']]) {
    const r=spawnSync(process.execPath,['scripts/caption-diff.cjs','--review-only',...extra,...files],{encoding:'utf8'});
    assert.equal(r.status,3);
    assert.doesNotMatch(r.stdout+r.stderr,/Private|출발할|group-review-/);
    const report=JSON.parse(r.stdout);
    assert.equal(report.counts.split,1);
    assert.deepEqual(report.reviewReasons,{internal_gap:1});
    if(extra.length) assert.equal(report.changes,undefined);
    else assert.deepEqual(report.changes.map(c=>c.reason),['internal_gap']);
  }
});

test('unchanged sentence across different cue boundaries is one resegment',()=>{
  const a=join(cue(0,2,'Open the'),cue(2,4,'gate now'));
  const b=join(cue(0,2,'Open'),cue(2,4,'the gate now'));
  assert.equal(diff(a,b).counts.text,2);
  for (const r of [compare(a,b),compare(b,a)]) {
    assert.equal(r.counts.resegment,1);
    assert.equal(r.counts.text,0);
    assert.deepEqual(r.changes,[{type:'resegment',before:1,beforeEnd:2,after:1,afterEnd:2,startMs:0,endMs:0}]);
  }
  assert.equal(compare(a,b+'!').counts.resegment,0);
  assert.equal(compare(a,join(cue(0,1,'Open the'),cue(1,4,'gate now'))).counts.resegment,0);
});
test('Korean 2 to 3 resegmentation handles a verified shift and reversed order',()=>{
  const anchors=s=>[1,2,3].map(i=>cue(s+i,s+i+1,'title '+i));
  const a=join(...anchors(0),cue(4,6,'지금 문을'),cue(6,9,'열어 주세요'));
  const b=join(...anchors(30),cue(34,35,'지금'),cue(35,37,'문을 열어'),cue(37,39,'주세요'));
  const r=compare(a,b.normalize('NFD'));
  assert.equal(r.counts.timing,3);
  assert.deepEqual(r.changes.at(-1),{type:'resegment',before:4,beforeEnd:5,after:4,afterEnd:6,startMs:30000,endMs:30000});
  assert.equal(compare(b,a).changes.at(-1).endMs,-30000);
  assert.doesNotMatch(JSON.stringify(r),/지금|문을|title/);
});
test('uncertain resegmentation reports a gap or boundary conflict',()=>{
  const a=join(cue(0,2,'One two'),cue(2,4,'three'));
  const b=join(cue(0,1,'One'),cue(2,4,'two three'));
  assert.deepEqual(compare(a,b).reviewReasons,{internal_gap:1});
  assert.deepEqual(compare(a,join(cue(0,2,'One'),cue(2,5,'two three'))).reviewReasons,{outer_timing:1});
});

test('unrelated overlaps before and after a clean group do not block it',()=>{
  const lead=join(cue(0,3,'lead'),cue(1,2,'second'));
  const tail=join(cue(6,8,'later'),cue(7,9,'overlap'));
  const a=join(lead,cue(3,6,'One two'),tail);
  const b=join(lead,cue(3,4,'One'),cue(4,6,'two'),tail);
  assert.deepEqual(compare(a,b).changes.map(c=>c.type),['split']);
  assert.deepEqual(compare(b,a).changes.map(c=>c.type),['merge']);
  const c=join(lead,cue(3,4,'One two'),cue(4,6,'three'),tail);
  const d=join(lead,cue(3,5,'One'),cue(5,6,'two three'),tail);
  assert.equal(compare(c,d).counts.resegment,1);
});
test('an earlier long cue crossing a short anchor still blocks grouping',()=>{
  const lead=join(cue(0,5,'long'),cue(1,2,'short'));
  const a=join(lead,cue(3,6,'One two'));
  const b=join(lead,cue(3,4,'One'),cue(4,6,'two'));
  for (const r of [compare(a,b),compare(b,a)]) {
    assert.deepEqual(r.reviewReasons,{timeline_order_or_overlap:1});
    assert.equal(r.counts.split+r.counts.merge,0);
  }
});
test('a following cue crossing the group boundary still needs review',()=>{
  const tail=cue(2,4,'overlap');
  assert.deepEqual(compare(join(whole,tail),join(parts,tail)).reviewReasons,
    {timeline_order_or_overlap:1});
});
test('out of order starts keep the conservative fallback',()=>{
  const tail=join(cue(7,8,'late'),cue(4,5,'early'));
  assert.deepEqual(compare(join(whole,tail),join(parts,tail)).reviewReasons,
    {timeline_order_or_overlap:1});
});

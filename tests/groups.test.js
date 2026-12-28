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

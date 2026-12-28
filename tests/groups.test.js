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

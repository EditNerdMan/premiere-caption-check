'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {prepare,preview,build,match,writePair}=require('../studio26/repair.js');
const {host}=require('../studio26/host.js');
const source='1\r\n00:00:01,000 --> 00:00:03,000\r\n안녕  세상\r\n\r\n2\r\n00:00:02,800 --> 00:00:03,300\r\nWorld';
const link={tb:8475667200,end:254016000000*10};
function selected(){const p=prepare(source);p.items[0].selected=true;return p;}
test('repair trims overlaps, preserves unchanged cue and input',()=>{
  const p=selected(),out=build(p,link);
  assert.match(preview(p,0),/03,000.*→.*02,800/s);
  assert.equal(p.text,source);
  assert.equal(out.text,'1\n00:00:01,000 --> 00:00:02,800\n안녕 세상\n\n2\n00:00:02,800 --> 00:00:03,300\nWorld\n');
  assert.equal(out.chosen.length,1);
  assert.throws(()=>build(prepare(source),link),/timing/);
});
test('partial comparison keeps unpicked changes and rejects bad pairing',()=>{
  const clean=source.replace('03,000','02,000');
  const p=prepare(clean,clean.replace('World','Moon').replace('안녕','Hello'));
  p.items[1].selected=true;
  const out=build(p,link);
  assert.match(out.text,/안녕  세상/);assert.match(out.text,/Moon/);
  assert.throws(()=>prepare(clean,clean.replace('01,000','01,100')),/pair/);
  assert.throws(()=>prepare(clean,clean.split('\r\n\r\n')[0]),/pair/);
  assert.throws(()=>prepare(clean.replace('World',' ')),/format/);
  assert.throws(()=>build(prepare(clean),link),/changes/);
});
test('rejects collapsed, past-end and out-of-order cues',()=>{
  const p=selected();
  assert.throws(()=>build(p,{...link,end:link.tb*98}),/timing/);
  for(const ms of [1001,900]){p.items[0].b.end=ms;assert.throws(()=>build(p,link),/timing/);}
});
test('detects collisions for unchanged cues too, accepts touching intervals',()=>{
  const p=selected();
  assert.deepEqual(build(p,link,[{start:84,end:99}]).conflicts,[1]);
  assert.deepEqual(build(p,link,[{start:0,end:30},{start:99,end:112}]).conflicts,[]);
});
test('placement uses one track and counts unmatched duplicates',()=>{
  const p=selected(),a={start:30,end:84,track:0},b={start:84,end:99,track:0};
  assert.equal(match(p,link,[a,{...b,track:1}]).hits,1);
  assert.deepEqual(match(p,link,[b,a,b]),{track:0,hits:2,extra:1,first:-1});
  assert.equal(match(p,link,[a,{...b,end:100}]).first,1);
  assert.equal(match(p,link,[]).hits,0);
});
test('backup is verified before creating edited file and neither may overwrite',async()=>{
  const files=[],folder={createFile:async(name,options)=>{
    assert.equal(options.overwrite,false);
    const f={name,write:async text=>{f.text=text;},read:async()=>f.text};files.push(f);return f;
  }};
  const p=selected(),out=build(p,link);
  await writePair(folder,p,out,123);
  assert.deepEqual(files.map(f=>f.text),[source,out.text]);
  let calls=0;
  await assert.rejects(writePair({createFile:async()=>{calls++;return {write:async()=>{},read:async()=>''};}},p,out,124),/verify/);
  assert.equal(calls,1);
});
test('host fails closed when track items cannot be read',async()=>{
  const time={ticks:'100'},s={guid:'s',getTimebase:()=>10,getZeroPoint:()=>time,getEndTime:()=>time,
    getPlayerPosition:()=>time,getVideoTrackCount:()=>1,getAudioTrackCount:()=>1,getCaptionTrackCount:()=>1};
  const api=host({Project:{getActiveProject:()=>({guid:'p',getActiveSequence:()=>s})}},'26.0.2');
  await assert.rejects(api.captionRanges(await api.bind()),/unreadable/);
});

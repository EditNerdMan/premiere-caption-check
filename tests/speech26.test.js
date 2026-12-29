'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {dictionary,speech,textEdits,summary,batch}=require('../studio26/speech.js');
const {prepare,build}=require('../studio26/repair.js');
const cue=s=>'1\n00:00:00,000 --> 00:00:02,000\n'+s;
const inspect=(s,terms=[])=>speech(cue(s),terms).items[0];
test('Korean candidates are opt-in, preserve timing and speaker labels',()=>{
  const item=inspect('진행 / 할수있어요. 출발해도 되요?');
  assert.equal(item.b.body,'진행 / 할 수 있어요. 출발해도 돼요?');
  assert.equal(item.selected,false);
  assert.equal(item.a.end,item.b.end);
  assert.equal(inspect('오늘 시작하는건가요?').b.body,'오늘 시작하는 건가요?');
  assert.equal(inspect('이미 할 수 있어요').changed,false);
  assert.equal(inspect('갈수록 맑아요').changed,false);
});
test('dictionary protects phrases and matches metacharacters literally without cascading',()=>{
  const terms=dictionary('할수있다\n별+밤\t밤하늘\n밤하늘\t하늘\n별\t낮');
  assert.equal(inspect('할수있다 별+밤',terms).b.body,'할수있다 밤하늘');
  assert.equal(inspect('별 / 별+밤',terms).b.body,'별 / 밤하늘');
  for(const s of ['a\tb\tc','a\na','a\t','<a>','a'.repeat(51)])assert.throws(()=>dictionary(s),/dictionary/);
});
test('markup, links, sound cues and two-speaker lines pass through',()=>{
  for(const s of ['<i>되요</i>','지금 되요 https://test.invalid','[박수] 되요','- 할수있어\n- 되요'])
    assert.equal(inspect(s).changed,false);
});
test('wrapping preserves words, prior line breaks and protected terms',()=>{
  const term='새벽 하늘 관측소';
  const s='오늘 떠나는 여행은 새벽 하늘 관측소 입구에서 출발합니다';
  const result=speech(cue(s),dictionary(term),'wrap').items[0];
  assert.ok(result.flags.includes('wrap'));
  assert.ok(result.b.body.includes(term));
  assert.equal(result.b.body.replace('\n',' '),s);
  assert.equal(inspect(result.b.body).changed,false);
});
test('speech warnings never extend or delete dialogue',()=>{
  const r=inspect('네 네 네 '+ '가'.repeat(55));
  assert.ok(['repeat','long','fast'].every(x=>r.flags.includes(x)));
  assert.equal(r.changed,false);
});
test('text-only repair keeps pre-existing overlapping cues, timeline blocks them',()=>{
  const text=cue('여기서 되요?')+'\n\n2\n00:00:01,500 --> 00:00:03,000\n할수있어';
  const plan=speech(text);
  assert.throws(()=>textEdits(plan),/changes/);
  plan.items[0].selected=true;
  assert.equal(textEdits(plan).text,text.replace('되요','돼요')+'\n');
  assert.throws(()=>build(plan,{tb:8475667200,end:2540160000000}),/timing/);
  assert.throws(()=>textEdits(prepare(text)),/format/);
});
test('batch reads sequentially and counts failures without source or path disclosure',async()=>{
  let active=0,max=0;
  const files=['bad',cue('별빛 관측소'),cue('될수있어')].map(text=>({read:async()=>{
    max=Math.max(max,++active);await Promise.resolve();active--;return text;
  }}));
  const report=await batch(files,[]);
  assert.equal(max,1);assert.equal(report.files,2);assert.equal(report.failed,1);
  assert.equal(report.changes,1);assert.ok(!JSON.stringify(report).includes('별빛'));
  await assert.rejects(batch(Array(101).fill(files[0]),[]),/batch/);
});
test('10k cues round-trip without timestamp drift',()=>{
  const clock=n=>new Date(n*1000).toISOString().slice(11,19)+',000';
  const input=Array.from({length:10000},(_,i)=>[i+1,clock(i)+' --> '+clock(i+1),'할수있어요'].join('\n')).join('\n\n');
  const plan=speech(input);
  assert.equal(summary(plan).changes,10000);
  for(const x of plan.items)x.selected=true;
  assert.equal(textEdits(plan).text,input.replace(/할수있어요/g,'할 수 있어요')+'\n');
});

'use strict';
const test=require('node:test'),assert=require('node:assert/strict');
const {speech,context,dictionary,textEdits}=require('../studio26/speech.js');
const {learnTerms,audit}=require('../studio26/delivery.js');
const sub=(...lines)=>lines.map((text,i)=>[i+1,'00:00:0'+i+',000 --> 00:00:0'+(i+1)+',000',text].join('\n')).join('\n\n');
const line='맑게 개인 하늘을 보면, 어제보다 더 멀리 갈 수 있을 것 같아요';
test('Keep lines preserves dialogue while retaining warning and optional line suggestions',()=>{
  const s=sub(line);
  const p=speech(s);
  assert.equal(p.items[0].changed,false);assert.ok(p.items[0].flags.includes('long'));
  const split=speech(s,[],'wrap').items[0];
  assert.equal(split.b.body.replace('\n',' '),line);assert.ok(split.changed);
  assert.throws(()=>speech(s,[],'unknown'));
  assert.equal(audit(s,undefined,s).stats.falseAlarm,0);
  assert.equal(audit(s,undefined,s,[],'wrap').stats.falseAlarm,1);
});
test('Dialogue requires a natural boundary and preserves speaker prefix',()=>{
  const p=speech(sub('가 / 시원한 바람이 불고 있어요. 여기서 잠깐 쉬었다 출발하면 좋겠습니다'),[],'talk');
  assert.match(p.items[0].b.body,/있어요\.\n/);
  assert.equal(speech(sub('가나다라마바사 아자차카타파하 가나다라 아자차카타파하 가나다라마바사'.replace(/다/g,'라')),[],'talk').items[0].changed,false);
});
test('context is bounded by speaker, gaps and overlaps',()=>{
  const p=speech(sub('A / 첫째','A / 둘째','B / 마지막'));
  assert.deepEqual(context(p,1),['A / 첫째','']);
  p.items[0].a.end=1100;assert.deepEqual(context(p,1),['','']);
  p.items[0].a.end=1000;p.items[1].a.ms=2300;assert.equal(context(p,1)[0],'');
});
test('Korean endings and case are suggestions, glossary and protected turns take precedence',()=>{
  const p=speech(sub('무엇을 할려고 해요?','늦을때마다 pdf를 봐요','왠만하면 어떻하죠','USB와 ITQ','[pdf를 열어요]','pdf를 봐요'),dictionary('pdf'));
  assert.deepEqual(p.items.map(x=>x.b.body),['무엇을 하려고 해요?','늦을 때마다 pdf를 봐요','웬만하면 어떡하죠','USB와 ITQ','[pdf를 열어요]','pdf를 봐요']);
  assert.equal(speech(sub('pdf를 봐요')).items[0].b.body,'PDF를 봐요');
  assert.equal(p.items.some(x=>x.selected),false);
  p.items[1].selected=true;
  assert.equal(textEdits(p).chosen.length,1);
});
test('local glossary candidates require repeated unique aligned pairs with no contrary evidence',()=>{
  const a=sub('오늘 Pdf 열기','내일 Pdf 복사'),b=sub('오늘 PDF 열기','내일 PDF 복사');
  assert.deepEqual(learnTerms(a,b),[['Pdf','PDF']]);
  assert.deepEqual(learnTerms(a,a),[]);
  assert.deepEqual(learnTerms(a,b.replace('PDF','Pdf')),[]);
  assert.deepEqual(learnTerms(a,b.replace('PDF','PDf')),[]);
  assert.deepEqual(learnTerms(a,b.replace('00:00:02','00:00:03')),[]);
  assert.deepEqual(learnTerms(a,b.replace(/PDF/g,'새문장')),[]);
});

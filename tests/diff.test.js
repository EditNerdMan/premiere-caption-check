const {test}=require('node:test'),a=require('node:assert/strict');
const {diff}=require('../preview26/diff');
const fs=require('node:fs'),vm=require('node:vm');
const read=p=>fs.readFileSync(p,'utf8');
const cue=(s,text,id=1)=>id+'\n00:00:'+String(s).padStart(2,'0')+',000 --> 00:00:'+String(s+1).padStart(2,'0')+',000\n'+text;
const join=(...rows)=>rows.join('\n\n');
const sample=read('examples/before-en.srt'),fixed=read('examples/after-en.srt');
test('millisecond offsets and no dialogue in report',()=>{
 const r=diff(sample,fixed);
 a.deepEqual(r.changes,[{type:'timing',before:2,after:2,startMs:200,endMs:700}]);
 a.equal(r.counts.unchanged,2);
 a.doesNotMatch(JSON.stringify(r),/First light/);
});
test('insertion and deletion do not cascade across renumbered subtitles',()=>{
 const x=join(cue(1,'A'),cue(3,'B',2)),y=join(cue(1,'A'),cue(2,'Extra',2),cue(3,'B',3));
 a.deepEqual(diff(x,y).changes,[{type:'added',before:null,after:2}]);
 a.deepEqual(diff(y,x).changes,[{type:'removed',before:2,after:null}]);
});
test('duplicate wording uses time to place inserted occurrence',()=>{
 const r=diff(join(cue(1,'Yes'),cue(4,'Yes')),join(cue(1,'Yes'),cue(2,'Yes'),cue(4,'Yes')));
 a.equal(r.changes.length,1);a.equal(r.changes[0].after,2);
});
test('wording and timing are independent',()=>{
 a.equal(diff(cue(0,'가'),cue(0,'나')).counts.text,1);
 a.equal(diff(cue(0,'가'),cue(0,'나').replace('01,000','01,100')).counts.both,1);
 a.equal(diff(cue(0,'가'),'\uFEFF'+cue(0,'가'.normalize('NFD')).replaceAll('\n','\r\n')).counts.unchanged,1);
});
test('bad input and excessive gaps',()=>{
 a.throws(()=>diff('broken',fixed));a.throws(()=>diff(sample,'\0'));
 const many=Array(501).fill(cue(1,'Repeat')).join('\n\n');
 a.equal(diff(many,many).counts.unchanged,501);
 a.equal(diff(many,many.replaceAll('Repeat','Other')).counts.review,1);
});
test('10k unique cues remain aligned',()=>{
 const many=Array.from({length:10000},(_,i)=>cue(0,'Line '+i)).join('\n\n');
 a.equal(diff(many,many).counts.unchanged,10000);
});
test('preview sample, picker cancellation, local pair and reset',async()=>{
 const els={},queue=[];
 for(const [,id] of read('preview26/index.html').matchAll(/id="([^"]+)"/g))els[id]={};
 vm.runInNewContext(read('preview26/main.js'),{document:{getElementById:id=>els[id]},require:id=>{
  if(id==='./diff.js')return {diff};
  a.equal(id,'uxp');return {storage:{localFileSystem:{getFileForOpening:async()=>queue.shift()}}};
 }});
 els.example.onclick();a.match(els.result.textContent,/시간 1/);els.language.onclick();
 const expected=els.result.textContent;a.match(expected,/\+200 \/ \+700/);
 await els.after.onclick();a.equal(els.result.textContent,expected);
 queue.push({read:async()=>sample},{read:async()=>fixed});
 await els.before.onclick();await els.after.onclick();a.equal(els.result.textContent,expected);
 queue.push({read:async()=>sample},{read:async()=>join(...Array.from({length:7},(_,i)=>cue(i,'New '+i)))});
 await els.before.onclick();await els.after.onclick();
 els.next.onclick();a.match(els.result.textContent,/2 \/ 3/);
 els.prev.onclick();a.match(els.result.textContent,/1 \/ 3/);
 els.clear.onclick();a.match(els.result.textContent,/original/);
});

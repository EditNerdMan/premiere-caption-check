const {test}=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const source=require('node:fs').readFileSync(require.resolve('../director/panel/engine.js'),'utf8');
function panel(){
 const doc={getElementById:()=>({})};
 const context=vm.createContext({document:doc,require:()=>({storage:{}})});
 vm.runInContext(source,context);
 return context;
}
test('Director 4 exports fractional frames as SRT',()=>{
 const ui=panel();
 const cue={start:30,end:60,text:'테스트'};
 assert.equal(ui.serialize([cue],8475667200),'1\n00:00:01,001 --> 00:00:02,002\n테스트\n\n');
 assert.throws(()=>ui.serialize([cue,cue],8475667200));
 assert.throws(()=>ui.serialize([{...cue,text:'\n'}],8475667200));
});
test('Director 4 does not commit an unsuccessful revision',async()=>{
 const ui=panel();
 vm.runInContext("reviewSession={frames:[1],cursor:0,tb:8475667200,graphics:[{start:1,end:31,text:'original'}],dir:{createFile:async()=>({write:async()=>{},read:async()=>''})}};currentSession=async()=>reviewSession",ui);
 await assert.rejects(ui.revision('edited'),/SRT mismatch/);
 assert.equal(vm.runInContext('reviewSession.graphics[0].text',ui),'original');
});

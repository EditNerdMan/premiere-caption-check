const {test}=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const source=require('node:fs').readFileSync(require.resolve('../director/panel/engine.js'),'utf8');
function panel(fail){
 const items=[];
 let active;
 const editor={insertMogrtFromPath:(_,start)=>{
  let end,value='';
  const param={displayName:'Caption',getStartValue:()=>({value}),createKeyframe:v=>v,createSetValueAction:v=>()=>{if(!fail)value=v}};
  const chain={getComponentCount:()=>1,getComponentAtIndex:()=>({getParamCount:()=>1,getParam:()=>param})};
  const item={createSetEndAction:t=>()=>{end=t},getStartTime:()=>start,getEndTime:()=>end,getComponentChain:()=>chain};
  items.push(item);return [item];
 }};
 const proof={guid:2,setPlayerPosition:()=>{},getVideoTrack:()=>({getTrackItems:()=>items})};
 active={guid:1,name:'edit',getVideoTrack:()=>({getTrackItems:()=>[{getProjectItem:()=>1}]})};
 const p={path:'proof',getActiveSequence:()=>active,getRootItem:()=>1,createSequenceFromMedia:()=>proof,openSequence:()=>{},setActiveSequence:s=>{active=s},lockedAccess:f=>f(),executeTransaction:f=>{f({addAction:a=>a()});return true}};
 const host={Project:{getActiveProject:()=>p},SequenceEditor:{getEditor:()=>editor},TickTime:{createWithTicks:ticks=>({ticks})},Constants:{TrackItemType:{CLIP:1}},ClipProjectItem:{cast:x=>x}};
 const ctx=vm.createContext({p,s:active,document:{getElementById:()=>({})},require:n=>n==='uxp'?{storage:{}}:host});
 vm.runInContext(source,ctx);
 vm.runInContext('reviewSession={p,s,tb:8475667200,graphics:Array.from({length:15},(_,i)=>({start:100*i,end:100*i+60,text:"test "+i}))}',ctx);
 return {ctx,items};
}
test('Director 6 caps a proof at 12 editable captions',async()=>{
 const {ctx,items}=panel(false);
 assert.match(await ctx.placeGraphic('file',true),/^12 graphics verified/);
 assert.equal(items.length,12);
});
test('Director 6 stops on the first text readback failure',async()=>{
 const {ctx,items}=panel(true);
 await assert.rejects(ctx.placeGraphic('file',true),/직접 입력/);
 assert.equal(items.length,1);
});
test('Director 7 processes all 15 captions in explicit full mode',async()=>{
 const {ctx,items}=panel(false);
 assert.match(await ctx.placeGraphic('file','all'),/^15 graphics verified/);
 assert.equal(items.length,15);
});
test('Director 8 cue navigation uses actual sequence timebase',()=>{
 const {ctx}=panel(false);
 assert.deepEqual(Array.from(ctx.cueFrames([{at:1.001}],8475667200,60)),[30]);
 assert.throws(()=>ctx.cueFrames([{at:2.002}],8475667200,60));
 assert.throws(()=>ctx.cueFrames([{at:-1}],8475667200,60));
});

'use strict'
const test=require('node:test'),a=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm')
const {inspectCaptions:inspect,explain,exampleSRT}=require('../panel/audit')
const read=p=>fs.readFileSync(__dirname+'/../'+p,'utf8')
const before=read('examples/before.srt'),after=read('examples/after.srt')
const flags=(s,limit=12)=>inspect(s,limit).map(r=>r.flags)
const cue=(x,y,s='x')=>'00:00:'+x+' --> 00:00:'+y+'\n'+s
test('reference pair matches demo',()=>{
 a.equal(before.trim(),exampleSRT)
 a.deepEqual(flags(before),[['overlap'],['fast','overlap'],[]])
 a.deepEqual(flags(after),[[],[],[]])
 a.equal(inspect(before,12)[1].speed,22)
 a.equal(inspect(after,12)[1].speed,11)
 a.equal(before.replace('02,800','03,000').replace('03,300','04,000'),after)
})
test('BOM CRLF and period timestamps',()=>a.deepEqual(inspect('\uFEFF'+before.replaceAll('\n','\r\n').replaceAll(',','.'),12),inspect(before,12)))
test('exclusive end, then 1ms overlap',()=>{
 a.deepEqual(flags(after.replace('03,000\n산','03,001\n산')),[['overlap'],['overlap'],[]])
})
test('nested intervals and file order',()=>a.deepEqual(flags([cue('01,000','08,000'),cue('04,000','05,000'),cue('02,000','03,000')].join('\n\n')),[['overlap'],['overlap'],['order','overlap']]))
test('broken, reversed, zero, empty',()=>a.deepEqual(flags(['bad',cue('02,000','01,000'),cue('02,000','02,000'),cue('04,000','06,000','<i></i>')].join('\n\n')),[['format'],['duration'],['duration'],['empty']]))
test('normalize, remove tags, collapse spaces, count code points',()=>{
 const s=cue('01,000','02,000','<b>e\u0301</b>   🎬')
 a.deepEqual(flags(s,3),[[]]);a.deepEqual(flags(s,2),[['fast']])
})
test('invalid limits and size caps',()=>{
 for(const n of [0,81,3.1,NaN])a.throws(()=>inspect(before,n))
 for(const s of ['','x'.repeat(2000001),'x\n\n'.repeat(10001)])a.throws(()=>inspect(s,12))
 a.equal(inspect('x\n\n'.repeat(10000),80).length,10000)
})
test('truncate detail, preserve total, both languages',()=>{
 const rows=inspect('x\n\n'.repeat(101),12)
 a.match(explain(rows,true),/101 of 101/);a.match(explain(rows,false),/앞 100건/);a.doesNotMatch(explain(rows,true),/#101/)
})
function panel(){
 const els={},queue=[]
 for(const [,id] of read('panel/index.html').matchAll(/id="([^"]+)"/g))els[id]={}
 els.limit.value='12'
 vm.runInNewContext(read('panel/main.js'),{document:{getElementById:id=>els[id]},require:id=>{
 if(id==='./audit.js')return require('../panel/audit')
 a.equal(id,'uxp')
 return {storage:{localFileSystem:{getFileForOpening:async()=>queue.shift()}}}
 }})
 return {els,open:async(id,s)=>{queue.push(s===null?null:{read:async()=>s});await els[id].onclick()},out:()=>els.result.textContent}
}
test('mock UXP example, language, comparison, threshold',()=>{
 const {els,out}=panel();els.demo.onclick();a.match(out(),/확인 필요   2 → 0/)
 els.language.onclick();a.match(out(),/Flagged   2 → 0/)
 els.limit.value='10';els.limit.onchange();a.match(out(),/Flagged   2 → 1/)
})
test('mock UXP selection, cancellation, changed count, invalid input',async()=>{
 const {els,out,open}=panel();els.language.onclick();await els.compare.onclick();a.match(out(),/original first/)
 await open('pick',before);const prev=out();await open('compare',null);a.equal(out(),prev)
 await open('compare',after.split('\n\n')[0]);a.match(out(),/Check changed cue count/)
 await open('pick',after);a.match(out(),/0 of 3/);a.doesNotMatch(out(),/Before → after/)
 await open('pick','\0');a.match(out(),/Check file/)
})
test('identity, host and permissions',()=>{
 const m=JSON.parse(read('panel/manifest.json'))
 a.equal(m.id,'studio.sungjin.captioncheck');a.equal(m.entrypoints[0].id,'sungjinCaptionCheck')
 a.equal(m.name,'EditNerdMan Caption Check');a.equal(m.entrypoints[0].label.default,m.name);a.equal(m.version,'1.2.0')
 a.equal(m.host.app,'premierepro');a.equal(m.host.minVersion,'27.0.0')
 a.deepEqual(m.requiredPermissions,{localFileSystem:'request'})
})

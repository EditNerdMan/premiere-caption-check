'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const {execFileSync} = require('node:child_process');
const {createRequire} = require('node:module');

for (const source of ['packaged', 'rebuilt']) {
test(source + ' Lab loads, pages and compares selected SRTs', async t => {
  const dir = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'diff26-'));
  t.after(() => fs.rmSync(dir, {recursive:true, force:true}));
  const build = () => execFileSync('python3', ['scripts/lab26.py', dir], {encoding:'utf8'});

  const version = source === 'rebuilt' ? '0.2.2' : '0.2.0';
  const archive = path.join(dir, 'Caption-Diff-26-Lab-'+version+'.ccx');
  if (source === 'rebuilt') {
    assert.equal(build(), build());
  } else {
    const filename = path.basename(archive);
    const data = fs.readFileSync(path.join('packages/lab26', filename));
    const sha = require('node:crypto').createHash('sha256').update(data).digest('hex');
    assert.equal(sha, '71b53b968d89c76adf31c3fc935cbeeced9f5b53aff97d42313c08fbe3bd5d1b');
    assert.equal(fs.readFileSync('packages/lab26/SHA256SUMS','utf8').trim(), sha+'  '+filename);
    fs.writeFileSync(archive, data);
  }
  execFileSync('python3', ['-m','zipfile','-e',archive,dir]);
  const entry = path.join(dir,'main.js');
  const local = createRequire(entry);
  const manifest = local('./manifest.json');
  assert.equal(manifest.version, version);
  assert.equal(manifest.id, 'com.editnerdman.captiondiff26lab');
  assert.equal(manifest.entrypoints[0].id, 'captionDiff26Lab');
  assert.deepEqual(manifest.requiredPermissions, {localFileSystem:'request'});
  assert.deepEqual(manifest.host, {app:'premierepro',minVersion:'26.0.0'});
  const html = fs.readFileSync(path.join(dir,manifest.main),'utf8');
  const elements = Object.fromEntries([...html.matchAll(/id="([^"]+)"/g)].map(m=>[m[1],{}]));
  const queue = ['revision',null,'original'];
  const localFileSystem = {async getFileForOpening(options) {
    assert.equal(options.types.join(','),'srt');
    const side = queue.shift();
    if (typeof side === 'function') return {read:side};
    return side && {read:()=>fs.readFileSync('examples/shift-'+side+'.srt','utf8')};
  }};
  vm.runInNewContext(fs.readFileSync(entry,'utf8'), {
    document:{getElementById:id=>elements[id]},
    require:id=>id==='uxp'?{storage:{localFileSystem}}:local(id)
  });
  const result = () => elements.result.textContent;
  elements.example.onclick();
  assert.match(result(), /시간 5  둘 다 1/);
  elements.language.onclick();
  elements.next.onclick();
  assert.match(result(), /2 \/ 3[\s\S]*Both  #4 → #4   \+30000 \/ \+29800\nAdded  — → #5\nTiming  #5 → #6/);
  elements.next.onclick();
  elements.next.onclick();
  assert.match(result(), /3 \/ 3[\s\S]*Timing  #6 → #7/);
  elements.prev.onclick();
  assert.match(result(), /2 \/ 3/);
  elements.clear.onclick();
  await elements.before.onclick();
  await elements.after.onclick();
  assert.equal(result(),'Select a revision.');
  await elements.after.onclick();
  assert.match(result(), /7 → 6[\s\S]*Remove 1[\s\S]*Timing 5  Both 1/);
  assert.doesNotMatch(result(), /Platform|Yes|Doors closing/);
  elements.next.onclick();
  assert.match(result(), /Both  #4 → #4   -30000 \/ -29800\nRemoved  #5 → —/);
  const saved = result();
  queue.push(null, null);
  await elements.before.onclick();
  await elements.after.onclick();
  assert.equal(result(), saved);
  let release;
  const pending = new Promise(resolve => {release=resolve;});
  queue.push(()=>pending);
  const inFlight = elements.after.onclick();
  await elements.before.onclick();
  elements.clear.onclick();
  elements.example.onclick();
  assert.equal(result(), saved);
  release(fs.readFileSync('examples/shift-revision.srt','utf8'));
  await inFlight;
  assert.match(result(), /7 → 7[\s\S]*Same 7/);
  if (source === 'packaged') return;

  queue.push(()=>'bad timing', ()=>{throw Error('private path');}, ()=>'  ',
    ()=>'x'.repeat(2000001), ()=>'a\n\n'.repeat(10001), 'original');
  await elements.after.onclick();
  assert.match(result(), /Revision .*UTF-8.*\nOriginal kept/);
  elements.language.onclick();
  assert.match(result(), /수정본 .*UTF-8.*\n원본은 유지/);
  elements.language.onclick();
  for (const reason of [/Cannot read/, /empty/, /10,000 cues/, /10,000 cues/]) {
    await elements.after.onclick();
    assert.match(result(), reason);
    assert.doesNotMatch(result(), /private path|7 → 6/);
  }
  await elements.after.onclick();
  assert.match(result(), /7 → 6 .*1 \/ 3/);

  queue.push(()=>'bad original', 'original', 'revision');
  await elements.before.onclick();
  assert.match(result(), /Reselect the original/);
  await elements.after.onclick();
  assert.equal(queue.length, 2);
  await elements.before.onclick();
  await elements.after.onclick();
  assert.match(result(), /6 → 7/);

  queue.push(()=>'');
  await elements.after.onclick();
  elements.clear.onclick();
  assert.equal(result(), 'Select an original SRT.');
  queue.push(()=>'');
  await elements.before.onclick();
  elements.example.onclick();
  assert.match(result(), /6 → 7/);
  assert.equal(elements.review.disabled,true);
  const cue = (i,text) => '00:00:0'+i+',000 --> 00:00:0'+i+',800\n'+text;
  const repeated = doubles => Array.from({length:4},(_,i)=>{
    const reply=cue(2*i+1,'Yes');
    return [cue(2*i,'anchor'+i),reply,...(doubles?[reply]:[])].join('\n\n');
  }).join('\n\n');
  queue.push(()=>repeated(true),()=>repeated(false).replaceAll(',000',',100').replaceAll(',800',',900'),null,'original');
  await elements.before.onclick();
  await elements.after.onclick();
  assert.equal(elements.review.disabled,false);
  elements.next.onclick();
  const allPage=result();
  assert.match(allPage,/2 \/ 3/);
  elements.review.onclick();
  assert.match(result(),/1 \/ 2[\s\S]*Review only 4[\s\S]*Review ranges  #2–3 → #2\n/);
  assert.doesNotMatch(result(), /Timing  #/);
  elements.next.onclick();
  elements.next.onclick();
  elements.language.onclick();
  assert.match(result(), /2 \/ 2[\s\S]*검토 구간만 4[\s\S]*#11–12 → #8/);
  await elements.after.onclick();
  assert.match(result(), /검토 구간만 4/);
  elements.language.onclick();
  elements.review.onclick();
  assert.equal(result(),allPage);
  elements.review.onclick();
  await elements.before.onclick();
  assert.equal(elements.review.disabled,true);
  assert.equal(result(),'Select a revision.');
});
}

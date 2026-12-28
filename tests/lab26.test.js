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

  const archive = path.join(dir, 'Caption-Diff-26-Lab-0.2.0.ccx');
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
});
}

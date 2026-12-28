'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const cue='00:00:00,000 --> 00:00:01,000\nPrivate dialogue';
for(const lang of ['en','ko']) test(lang+' CLI identifies input problems without disclosing user data',t=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'diff-test-'));
  const file=path.join(dir,'customer-private.srt');
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  const good='examples/groups-original.srt';
  function check(input,reason,index=1) {
    if(input!==null) fs.writeFileSync(file,input);
    const files=[good,good];
    files[index]=file;
    const child=spawnSync(process.execPath,['scripts/caption-diff.cjs','--report='+lang,...files],{encoding:'utf8'});
    assert.equal(child.status,2);
    assert.equal(child.stdout,'');
    const side=lang==='ko'?['원본','수정본']:['Original','Revision'];
    assert.ok(child.stderr.startsWith(side[index]+' '));
    assert.match(child.stderr,reason);
    assert.doesNotMatch(child.stderr,/Private|customer|diff-test-|examples|\.srt|ENOENT|Error:|99/);
  }
  check(null,/permissions|권한/,0);
  check('\uFEFF \n',/empty|비어/);
  check(Buffer.from([0xff,0xfe]),/UTF-8/);
  check('A\0B',/UTF-8/,0);
  check(cue+'\r\n\r\n99\r\nPrivate',/#2 .*timestamp|#2 .*시각 형식/);
  check(cue+'\n\n99\n00:00:01,000 --> 00:00:01,000\nPrivate',/#2 .*end|#2 .*종료/,0);
  check(Array(10001).fill(cue).join('\n\n'),/10,000/);
  check('a'.repeat(2000001),/2,000,000/);
  check('가'.repeat(2000002),/2,000,000/,0);
});

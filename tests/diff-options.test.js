'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const os=require('node:os');
const path=require('node:path');
const {spawnSync}=require('node:child_process');
const script=path.resolve('scripts/caption-diff.cjs');
const run=(args,cwd)=>spawnSync(process.execPath,[script,...args],{cwd,encoding:'utf8'});

for(const lang of ['en','ko']) test(lang+' help works without reading files and includes a runnable example',()=>{
  const flag='--report='+lang;
  for(const args of [['--help',flag],[flag,'-h'],['Private','--help',flag]]) {
    const help=run(args);
    assert.equal(help.status,0);
    assert.equal(help.stderr,'');
    assert.doesNotMatch(help.stdout,/Private/);
    assert.match(help.stdout,lang==='ko'?/종료 코드/:/Exit codes/);
    assert.match(help.stdout,/10,000/);
    const example=help.stdout.trim().split('\n').at(-1).split(' ').slice(2);
    assert.ok(example.includes(flag));
    const result=run(example);
    assert.equal(result.status,3);
    assert.match(result.stdout,/120 ms/);
  }
});
test('invalid options, language conflicts and missing paths fail without echoing input',()=>{
  for(const [args,re] of [
    [['--Private','Private'],/Unknown option/],
    [['--report=ko','Private','-Private'],/알 수 없는 옵션/],
    [['--report=en','--report=ko','Private','Private'],/Choose one/],
    [['--report=ko','Private'],/원본과 수정본/]
  ]) {
    const child=run(args);
    assert.equal(child.status,2);
    assert.equal(child.stdout,'');
    assert.match(child.stderr,re);
    assert.doesNotMatch(child.stderr,/Private/);
  }
});
test('separator preserves filenames that look like flags',t=>{
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'diff-args-'));
  t.after(()=>fs.rmSync(dir,{recursive:true,force:true}));
  for(const name of ['--help','--summary'])
    fs.copyFileSync('examples/groups-original.srt',path.join(dir,name));
  const result=run(['--','--help','--summary'],dir);
  assert.equal(result.status,0);
  assert.deepEqual(JSON.parse(result.stdout).changes,[]);
});
test('stages preserve per-pass JSON, reject missing inputs and never print partial results',()=>{
  const base='examples/groups-original.srt',gap='examples/groups-gap.srt';
  const ok=run(['--stages','--summary',base,base,base]);
  assert.equal(ok.status,0);
  const stages=JSON.parse(ok.stdout).stages;
  assert.deepEqual(stages.map(x=>x.counts.unchanged),[4,4]);
  assert.ok(stages.every(x=>!x.changes));
  const later=run(['--stages','--review-only',base,base,gap]);
  assert.equal(later.status,3);
  assert.deepEqual(JSON.parse(later.stdout).stages.map(x=>x.changes.length),[0,1]);
  for(const [args,message] of [
    [[base,gap],/intermediate/],[[base,'Private',gap],/Intermediate/],
    [[base,gap,'Private'],/Final/],[[base,base,gap,gap],/intermediate/]
  ]){
    const result=run(['--stages',...args]);
    assert.equal(result.status,2);
    assert.equal(result.stdout,'');
    assert.match(result.stderr,message);
    assert.doesNotMatch(result.stderr,/Private/);
  }
});

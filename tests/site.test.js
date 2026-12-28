'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {checkSite}=require('../scripts/check-site.cjs');
const {buildWorker}=require('../scripts/build-worker.cjs');
const page=lang=>'<html lang="'+lang+'"><script src="compare.js"></script>'+
  ['diff','cmp-a','cmp-b','diff-example','diff-run','diff-only','diff-report','diff-save']
    .map(id=>'<div id="'+id+'"></div>').join('');
const site={
  'index.html':'<a href="check.html#diff">한국어</a>',
  'en.html':'<a href="check-en.html#diff">English</a>',
  'check.html':page('ko'),'check-en.html':page('en'),
  'compare.js':"new Worker('caption-diff-worker.js')",
  'caption-diff-worker.js':buildWorker()
};
test('both product guides point to the correct language and worker',()=>{
  checkSite(name=>site[name]);
});
test('detects a stale build, wrong language, missing link or duplicate control',()=>{
  for (const [file,value] of [
    ['caption-diff-worker.js','old'],['check-en.html',page('ko')],
    ['index.html',site['en.html']],['compare.js',''],
    ['check.html',page('ko')+'<div id="diff-run"></div>']
  ]) assert.throws(()=>checkSite(name=>name===file?value:site[name]),/missing|differs|mismatch/);
});

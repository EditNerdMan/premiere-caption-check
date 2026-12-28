'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {checkSite}=require('../scripts/check-site.cjs');
const {buildWorker}=require('../scripts/build-worker.cjs');
const page=lang=>'<html lang="'+lang+'"><script src="compare.js"></script>'+
  ['diff','cmp-a','cmp-b','diff-example','diff-run','diff-only','diff-report',
    'diff-sample','diff-share','diff-status','diff-actions','diff-source']
    .map(id=>'<div id="'+id+'"></div>').join('')+
  '<button id="diff-copy" aria-describedby="diff-source"></button>'+
  '<button aria-describedby="diff-source" id="diff-save"></button>';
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
test('export actions must describe the active report source in both languages',()=>{
  for (const name of ['check.html','check-en.html']) {
    for (const bad of [
      site[name].replace('id="diff-source"','id="diff-origin"'),
      site[name].replace('aria-describedby="diff-source"','aria-describedby="diff-source-old"'),
      site[name].replace('aria-describedby="diff-source" id="diff-save"','id="diff-save"')
    ]) assert.throws(()=>checkSite(file=>file===name?bad:site[file]),/missing/);
  }
});

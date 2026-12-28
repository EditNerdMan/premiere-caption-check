#!/usr/bin/env node
'use strict';
const fs=require('node:fs');
const path=require('node:path');
const {buildWorker}=require('./build-worker.cjs');
const base='https://editnerdman.github.io/caption-tools/';
const issue='https://github.com/EditNerdMan/premiere-caption-check/issues/new?template=caption-diff.md';
const views=['diff-all','diff-only','diff-summary'];
function checkControls(html,page) {
  const group=html.match(/<fieldset\b[^>]*>[\s\S]*?<\/fieldset>/g)
    ?.find(block=>block.includes('name="diff-view"'));
  const radios=group?.match(/<input\b[^>]*\sname="diff-view"[^>]*>/g);
  if(!group?.match(/<legend>[^<]+<\/legend>/) || radios?.length!==views.length)
    throw Error(page+' missing report group');
  for(const id of views) {
    const radio=radios.find(tag=>tag.includes(' id="'+id+'"'));
    if(!radio?.includes(' type="radio"') || !radio.includes(' aria-controls="diff-report"') ||
        /\schecked[\s=>]/.test(radio)!==(id==='diff-all'))
      throw Error(page+' report control mismatch for '+id);
  }
  const block=html.match(/<p id="diff-issue" hidden>([\s\S]*?)<\/p>/)?.[1];
  const links=block?.match(/<a\s[^>]*>/g);
  if(links?.length!==1 || !links[0].includes(' href="'+issue+'"') ||
     !links[0].includes(' referrerpolicy="no-referrer"') ||
     !links[0].includes(' aria-describedby="diff-privacy"') ||
     !block.match(/<small id="diff-privacy">[^<]+<\/small>/))
    throw Error(page+' sample feedback mismatch');
}
function checkSite(read) {
  for (const [home,page,lang] of [['index.html','check.html','ko'],['en.html','check-en.html','en']]) {
    const target=page+'#diff';
    if (!read(home).includes('href="'+target+'"')) throw Error(home+' missing comparison link');
    const html=read(page);
    if (!html.includes('<html lang="'+lang+'"') || !html.includes('src="compare.js"'))
      throw Error(page+' language or script mismatch');
    for (const id of ['diff','cmp-a','cmp-b','diff-example','diff-run',...views,'diff-issue','diff-privacy','diff-report',
      'diff-sample','diff-share','diff-status','diff-actions','diff-source','diff-copy','diff-save']) {
      if (html.match(new RegExp('\\sid="'+id+'"','g'))?.length!==1) throw Error(page+' missing or duplicate '+id);
    }
    checkControls(html,page);
    for(const id of ['diff-copy','diff-save']) {
      const button=html.match(/<button\b[^>]*>/g)?.find(tag=>tag.match(/\sid="([^"]+)"/)?.[1]===id);
      const labels=button?.match(/\saria-describedby="([^"]+)"/)?.[1].split(/\s+/);
      if(!labels?.includes('diff-source')) throw Error(page+' missing source description for '+id);
    }
    for(const file of ['docs/diff26.md',lang==='en'?'README.md':'docs/ko.md']) {
      const guide=fs.readFileSync(path.join(__dirname,'..',file),'utf8');
      if(!guide.includes(']('+issue+')')) throw Error(file+' missing sample feedback link');
      if(!guide.includes(']('+base+target+')')) throw Error(file+' missing '+target);
    }
  }
  if(!read('compare.js').includes("new Worker('caption-diff-worker.js')"))
    throw Error('Worker entry point mismatch');
  if(read('caption-diff-worker.js')!==buildWorker()) throw Error('Worker differs from the local build');
}
if(require.main===module) {
  if(process.argv.length!==3) {
    console.error('node scripts/check-site.cjs SITE_DIRECTORY');
    process.exitCode=2;
  } else {
    try {
      checkSite(name=>fs.readFileSync(path.join(process.argv[2],name),'utf8'));
      console.log('OK · Korean and English Caption Diff links, controls and worker');
    } catch(error) {
      console.error(error.code?'Cannot read site files':error.message);
      process.exitCode=1;
    }
  }
}
module.exports={checkSite};

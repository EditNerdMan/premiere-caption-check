#!/usr/bin/env node
'use strict';
const fs=require('node:fs');
const {diff}=require('./align.cjs');
const args=process.argv.slice(2);
const options=new Set();
while (['--groups','--summary','--review-only','--times'].includes(args[0])) options.add(args.shift());
const reviewOnly=options.has('--review-only');
const summary=options.has('--summary');
function load(path) {
  const info=fs.statSync(path);
  if(!info.isFile() || info.size>6000003) throw Error();
  return new TextDecoder('utf-8',{fatal:true}).decode(fs.readFileSync(path));
}
if(args.length!==2 || args.includes('--help')) {
  console.error('node scripts/caption-diff.cjs [--summary] [--groups] [--review-only] [--times] original.srt revision.srt');
  process.exitCode=args.includes('--help')?0:2;
} else {
  try {
    const report=diff(load(args[0]),load(args[1]),{
      groups:reviewOnly || options.has('--groups'),
      times:!summary && options.has('--times')
    });
    if(summary) delete report.changes;
    else if(reviewOnly) report.changes=report.changes.filter(item=>item.type==='review');
    console.log(JSON.stringify(report,null,2));
    if(report.counts.review) process.exitCode=3;
  } catch {
    console.error('Check both files, UTF-8, cue timings and input limits.');
    process.exitCode=2;
  }
}

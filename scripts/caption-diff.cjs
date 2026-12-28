#!/usr/bin/env node
'use strict';
const fs=require('node:fs');
const {diff}=require('./align.cjs');
const args=process.argv.slice(2);
const options=new Set();
while (['--groups','--summary','--review-only','--times','--report=ko','--report=en'].includes(args[0])) options.add(args.shift());
const reports=[...options].filter(option=>option.startsWith('--report='));
const language=reports[0]?.slice('--report='.length);
const reviewOnly=options.has('--review-only');
const summary=options.has('--summary');
function load(path) {
  const info=fs.statSync(path);
  if(!info.isFile() || info.size>6000003) throw Error();
  return new TextDecoder('utf-8',{fatal:true}).decode(fs.readFileSync(path));
}
if(reports.length>1 || args.length!==2 || args.includes('--help')) {
  console.error('node scripts/caption-diff.cjs [--summary] [--groups] [--review-only] [--times] [--report=ko|--report=en] original.srt revision.srt');
  process.exitCode=args.includes('--help')?0:2;
} else {
  try {
    const report=diff(load(args[0]),load(args[1]),{
      groups:!!language || reviewOnly || options.has('--groups'),
      times:!summary && (!!language || options.has('--times'))
    });
    if(summary) delete report.changes;
    else if(reviewOnly) report.changes=report.changes.filter(item=>item.type==='review');
    console.log(language ? require('./report.cjs').renderReport(report,language,reviewOnly)
      : JSON.stringify(report,null,2));
    if(report.counts.review) process.exitCode=3;
  } catch {
    console.error('Check both files, UTF-8, cue timings and input limits.');
    process.exitCode=2;
  }
}

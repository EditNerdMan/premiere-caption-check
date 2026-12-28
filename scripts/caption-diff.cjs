#!/usr/bin/env node
'use strict';
const fs=require('node:fs');
const {diff}=require('../preview26/diff.js');
const args=process.argv.slice(2);
const summary=args[0]==='--summary';
if(summary) args.shift();
function load(path) {
  const info=fs.statSync(path);
  if(!info.isFile() || info.size>6000003) throw Error();
  return new TextDecoder('utf-8',{fatal:true}).decode(fs.readFileSync(path));
}
if(args.length!==2 || args.includes('--help')) {
  console.error('node scripts/caption-diff.cjs [--summary] original.srt revision.srt');
  process.exitCode=args.includes('--help')?0:2;
} else {
  try {
    const report=diff(load(args[0]),load(args[1]));
    if(summary) delete report.changes;
    console.log(JSON.stringify(report,null,2));
    if(report.counts.review) process.exitCode=3;
  } catch {
    console.error('Check both files, UTF-8, cue timings and input limits.');
    process.exitCode=2;
  }
}

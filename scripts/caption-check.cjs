#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const {inspectCaptions} = require('../panel/audit.js');
const options = process.argv.slice(2);
const help = 'node scripts/caption-check.cjs [--limit 12] [--json] [--summary] file.srt [more.srt ...]';
let limit = 12, json = false, summary = false;
const files = [];
function usage() { console.error(help); process.exit(2); }
while (options.length) {
  const arg = options.shift();
  if (arg === '--help') { console.log(help); process.exit(0); }
  else if (arg === '--json') json = true;
  else if (arg === '--summary') summary = true;
  else if (arg === '--limit') limit = Number(options.shift());
  else if (arg.startsWith('-')) usage();
  else files.push(arg);
}
if (!files.length || !Number.isInteger(limit) || limit < 1 || limit > 80) usage();
const reports = files.map(file => {
  try {
    const info = fs.statSync(file);
    if (!info.isFile() || info.size > 6000003) throw Error();
    const source = new TextDecoder('utf-8', {fatal:true}).decode(fs.readFileSync(file));
    if (/[\u0000\uFFFD]/.test(source)) throw Error();
    const rows = inspectCaptions(source, limit);
    const findings = rows.filter(row => row.flags.length);
    return {file, limit, cues:rows.length, flagged:findings.length, findings};
  } catch {
    return {file, error:'Check file access, UTF-8 encoding and input limits.'};
  }
});
// Summary mode drops paths and cue timings even when an input fails.
const output = summary ? reports.map((r, i) => {
  const file = 'Input ' + (i + 1);
  if (r.error) return {file, error:r.error};
  const counts = {};
  for (const row of r.findings) {
    for (const flag of row.flags) counts[flag] = (counts[flag] || 0) + 1;
  }
  return {file, limit, cues:r.cues, flagged:r.flagged, counts};
}) : reports;
if (json) console.log(JSON.stringify(output, null, 2));
else for (const r of output) {
  console.log(JSON.stringify(r.file), r.error || r.flagged+' of '+r.cues+' cues flagged');
  if (r.counts) for (const [flag, count] of Object.entries(r.counts)) console.log('  '+flag, count);
  for (const row of r.findings || []) console.log('  #'+row.n, row.flags.join(', '));
}
process.exitCode = reports.some(r=>r.error) ? 2 : Number(reports.some(r=>r.flagged));

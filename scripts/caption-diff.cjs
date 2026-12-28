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
const t=(ko,en)=>language==='ko'?ko:en;
class InputError extends Error {
  constructor(index,reason,cue) {
    const side=index===0?t('원본','Original'):t('수정본','Revision');
    super(side+(cue?' #'+cue:'')+' · '+reason);
  }
}
const sizeHint=t('파일당 UTF-16 코드 단위 2,000,000개까지 비교할 수 있습니다.',
  'Use up to 2,000,000 UTF-16 code units per file.');
function load(path,index) {
  let bytes;
  try {
    const info=fs.statSync(path);
    if(!info.isFile()) throw Error();
    if(info.size>6000003) throw new InputError(index,sizeHint);
    bytes=fs.readFileSync(path);
  } catch(error) {
    if(error instanceof InputError) throw error;
    throw new InputError(index,t('파일과 읽기 권한을 확인하세요.','Check the file and read permissions.'));
  }
  let text;
  try { text=new TextDecoder('utf-8',{fatal:true}).decode(bytes); }
  catch { throw new InputError(index,t('UTF-8로 다시 저장하세요.','Save as UTF-8.')); }
  if(text.length>2000000) throw new InputError(index,sizeHint);
  if(!text.trim()) throw new InputError(index,t('파일이 비어 있습니다.','The file is empty.'));
  if(/[\0\uFFFD]/.test(text)) throw new InputError(index,t('UTF-8과 손상된 문자를 확인하세요.',
    'Check UTF-8 and damaged characters.'));
  return text;
}
// Diagnose failed comparisons from the same decoded input. Never print raw exceptions.
function diagnose(sources) {
  const {inspectCaptions}=require('../preview26/audit.js');
  for(const [index,text] of sources.entries()) {
    try {
      const invalid=inspectCaptions(text,12).find(row=>row.start===undefined);
      if(invalid) return new InputError(index,invalid.flags.includes('duration')
        ?t('종료 시각이 시작보다 늦어야 합니다.','The end must follow the start.')
        :t('SRT 시각 형식을 확인하세요.','Check the SRT timestamp format.'),invalid.n);
    } catch(error) {
      if(error.message==='1–10,000') return new InputError(index,
        t('파일당 자막 10,000개까지 비교할 수 있습니다.','Use up to 10,000 cues per file.'));
    }
  }
}
if(reports.length>1 || args.length!==2 || args.includes('--help')) {
  console.error('node scripts/caption-diff.cjs [--summary] [--groups] [--review-only] [--times] [--report=ko|--report=en] original.srt revision.srt');
  process.exitCode=args.includes('--help')?0:2;
} else {
  let sources;
  try {
    sources=args.map(load);
    const report=diff(...sources,{
      groups:!!language || reviewOnly || options.has('--groups'),
      times:!summary && (!!language || options.has('--times'))
    });
    if(summary) delete report.changes;
    else if(reviewOnly) report.changes=report.changes.filter(item=>item.type==='review');
    console.log(language ? require('./report.cjs').renderReport(report,language,reviewOnly)
      : JSON.stringify(report,null,2));
    if(report.counts.review) process.exitCode=3;
  } catch(error) {
    const issue=error instanceof InputError?error:sources && diagnose(sources);
    console.error(issue?.message ?? t('두 파일의 형식과 입력 제한을 확인하세요.',
      'Check both files, UTF-8, cue timings and input limits.'));
    process.exitCode=2;
  }
}

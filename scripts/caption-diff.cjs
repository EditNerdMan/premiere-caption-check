#!/usr/bin/env node
'use strict';
const fs=require('node:fs');
const {diff}=require('./align.cjs');
const flags=new Set(['--stages','--groups','--summary','--review-only','--times','--report=ko','--report=en','--help','-h']);
const args=[],options=new Set();
let literal=false,unknown=false;
for(const arg of process.argv.slice(2)) {
  if(literal || !arg.startsWith('-')) args.push(arg);
  else if(arg==='--') literal=true;
  else if(flags.has(arg)) options.add(arg);
  else unknown=true;
}
const reports=[...options].filter(option=>option.startsWith('--report='));
const language=reports[0]?.slice('--report='.length);
const staged=options.has('--stages');
const reviewOnly=options.has('--review-only');
const summary=options.has('--summary');
const t=(ko,en)=>language==='ko'?ko:en;
class InputError extends Error {
  constructor(index,reason,cue) {
    const side=staged && index>0?(index===1?t('중간본','Intermediate'):t('최종본','Final')):index===0?t('원본','Original'):t('수정본','Revision');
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
const usage='node scripts/caption-diff.cjs [--summary] [--groups] [--review-only] [--times] [--report=ko|--report=en] [--] original.srt revision.srt';
const stageUsage='node scripts/caption-diff.cjs --stages [--report=ko|--report=en] original.srt intermediate.srt final.srt';
if(options.has('--help') || options.has('-h')) {
  console.log([
    usage,
    stageUsage,
    t('두 편집 단계의 결과를 나눠 표시합니다. 어느 단계든 검토 구간이 있으면 종료 코드 3입니다.',
      'Compare adjacent versions separately. Either stage can trigger exit code 3.'),
    t('파일당 UTF-8 SRT, 자막 최대 10,000개, UTF-16 코드 단위 최대 2,000,000개.',
      'UTF-8 SRT, up to 10,000 cues and 2,000,000 UTF-16 code units per file.'),
    t('기본 출력은 JSON입니다. --groups는 분할·병합, --times는 시각을 포함합니다.',
      'JSON is the default. --groups detects splits and merges. --times adds timestamps.'),
    t('--report=ko 또는 --report=en은 분할·병합과 시각을 포함한 텍스트 보고서입니다.',
      '--report=en or --report=ko prints a text report with grouping and timestamps.'),
    t('--review-only는 검토 구간만 자세히 표시합니다. --summary는 집계만 남기며 우선 적용됩니다.',
      '--review-only limits details to flagged ranges. --summary takes precedence and prints counts only.'),
    t('하이픈으로 시작하는 파일명은 -- 뒤에 넣으세요.',
      'Put names starting with a hyphen after --.'),
    t('종료 코드 0 완료, 2 입력 오류, 3 보고서 완료 및 검토 필요.',
      'Exit codes 0 complete, 2 invalid input, 3 report ready with ranges to review.'),
    'node scripts/caption-diff.cjs --report='+(language || 'en')+' --review-only examples/groups-original.srt examples/groups-gap.srt'
  ].join('\n'));
} else if(unknown || reports.length>1 || args.length!==(staged?3:2)) {
  console.error(unknown?t('알 수 없는 옵션입니다. 파일명 앞에 --를 사용할 수 있습니다.',
    'Unknown option. Use -- before filenames starting with a hyphen.'):
    reports.length>1?t('보고서 언어를 하나만 선택하세요.','Choose one report language.'):
    staged?t('원본, 중간본, 최종본 순서로 세 파일을 지정하세요.','Provide original, intermediate and final files in that order.'):
    t('원본과 수정본을 순서대로 지정하세요.','Provide the original and revision in that order.'));
  console.error(staged?stageUsage:usage);
  process.exitCode=2;
} else {
  let sources;
  try {
    sources=args.map(load);
    const results=sources.slice(1).map((after,index)=>{
      const report=diff(sources[index],after,{
        groups:staged || !!language || reviewOnly || options.has('--groups'),
        times:!summary && (!!language || options.has('--times'))
      });
      if(summary) delete report.changes;
      else if(reviewOnly) report.changes=report.changes.filter(item=>item.type==='review');
      return report;
    });
    const {renderReport,renderStages}=require('./report.cjs');
    if(language) console.log(staged?renderStages(results,language,reviewOnly):renderReport(results[0],language,reviewOnly));
    else console.log(JSON.stringify(staged?{stages:results}:results[0],null,2));
    if(results.some(r=>r.counts.review)) process.exitCode=3;
  } catch(error) {
    const issue=error instanceof InputError?error:sources && diagnose(sources);
    console.error(issue?.message ?? t('두 파일의 형식과 입력 제한을 확인하세요.',
      'Check both files, UTF-8, cue timings and input limits.'));
    process.exitCode=2;
  }
}

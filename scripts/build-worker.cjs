#!/usr/bin/env node
'use strict';
const fs=require('node:fs');
const path=require('node:path');

// Only the comparison engine and text formatter belong in the worker.
const sources=[
  ['audit','preview26/audit.js',{}],
  ['baseline','preview26/diff.js',{'./audit.js':'audit'}],
  ['engine','scripts/align.cjs',{'../preview26/diff.js':'baseline','../preview26/audit.js':'audit'}],
  ['report','scripts/report.cjs',{}]
];
function buildWorker() {
  const modules=sources.map(([name,file,imports])=>{
    const code=fs.readFileSync(path.join(__dirname,'..',file),'utf8')
      .replace(/\brequire\(['"]([^'"]+)['"]\)/g,(_,id)=>{
        if (!Object.hasOwn(imports,id)) throw Error('Unexpected dependency in '+file);
        return imports[id];
      });
    if (/\brequire\b/.test(code)) throw Error('Unresolved dependency in '+file);
    return 'const '+name+'=(()=>{\nconst module={exports:{}};\n'+code+'\nreturn module.exports;\n})();';
  });
  return [
    '// © 2026 EditNerdMan. All rights reserved.',
    '// Generated from EditNerdMan/premiere-caption-check with scripts/build-worker.cjs.',
    "'use strict';",'(()=>{',...modules,
    fs.readFileSync(path.join(__dirname,'worker-entry.js'),'utf8'),
    '})();',''
  ].join('\n');
}
if(require.main===module) process.stdout.write(buildWorker());
module.exports={buildWorker};

'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {execFileSync}=require('node:child_process');

test('published panel manifests stay distinct even with matching checksum files',()=>{
  const output=execFileSync('python3',['-B','tests/check_packages.py'],{encoding:'utf8'});
  assert.equal(new Set(output.trim().split('\n')).size,3);
});

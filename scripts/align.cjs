'use strict';
// Keep the shipped preview immutable. Use its matcher between verified time anchors.
const {diff: compareWindow} = require('../preview26/diff.js');
const {inspectCaptions} = require('../preview26/audit.js');

function cues(source) {
  if (/[\0\uFFFD]/.test(source)) throw Error('Invalid UTF-8');
  const blocks = source.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n').trim().split(/\n[ \t]*\n+/);
  return inspectCaptions(source, 12).map(({start,end}, i) => {
    if (start === undefined) throw Error('Invalid timing');
    const raw = blocks[i];
    const lines = raw.trim().split('\n');
    const text = lines.slice(/^\d+$/.test(lines[0].trim()) ? 2 : 1).join('\n').normalize('NFC');
    return {raw, text, start, end};
  });
}

function unique(rows, key) {
  const index = new Map();
  rows.forEach((row,i) => {
    if (!row.text) return;
    const id = key(row);
    index.set(id, index.has(id) ? -1 : i);
  });
  return index;
}

// Only infer a global offset with three distinct, independently identifiable
// lines and at least 80% support. Both endpoints must move by the same amount.
function offset(a,b) {
  const first = unique(a, r=>r.text), last = unique(b, r=>r.text);
  const votes = new Map();
  let total = 0;
  for (const [text,i] of first) {
    const j = last.get(text);
    if (i < 0 || !(j >= 0)) continue;
    total++;
    const delta = b[j].start - a[i].start;
    if (delta === b[j].end - a[i].end) votes.set(delta, (votes.get(delta)||0)+1);
  }
  for (const [delta,count] of votes) if (count >= 3 && count*5 >= total*4) return delta;
  return 0;
}

function diff(before,after) {
  const a = cues(before), b = cues(after);
  const shift = offset(a,b);
  const key = (r,d) => (r.start+d)+','+(r.end+d)+':'+r.text;
  const left = unique(a,r=>key(r,shift)), right = unique(b,r=>key(r,0));
  const anchors = [];
  for (const [id,i] of left) {
    const j = right.get(id);
    if (i < 0 || !(j >= 0)) continue;
    // A reorder invalidates the ordered time-anchor shortcut.
    if (anchors.length && anchors[anchors.length-1][1] >= j) return compareWindow(before,after);
    anchors.push([i,j]);
  }
  if (!anchors.length) return compareWindow(before,after);
  const counts = {unchanged:0,added:0,removed:0,text:0,timing:0,both:0,review:0};
  const changes = [];
  let i=0,j=0;
  const source = rows => rows.map(r=>r.raw).join('\n\n');
  for (const [p,q] of [...anchors,[a.length,b.length]]) {
    if (i < p && j < q) {
      const part = compareWindow(source(a.slice(i,p)),source(b.slice(j,q)));
      for (const name of Object.keys(counts)) counts[name] += part.counts[name];
      for (const item of part.changes) {
        for (const field of ['before','beforeEnd']) if (item[field]!=null) item[field]+=i;
        for (const field of ['after','afterEnd']) if (item[field]!=null) item[field]+=j;
        changes.push(item);
      }
    } else {
      for (; i<p; i++) {
        changes.push({type:'removed',before:i+1,after:null});
        counts.removed++;
      }
      for (; j<q; j++) {
        changes.push({type:'added',before:null,after:j+1});
        counts.added++;
      }
    }
    if (p===a.length) break;
    if (shift) {
      changes.push({type:'timing',before:p+1,after:q+1,startMs:shift,endMs:shift});
      counts.timing++;
    } else counts.unchanged++;
    i=p+1;
    j=q+1;
  }
  return {before:a.length,after:b.length,counts,changes};
}
module.exports={diff};

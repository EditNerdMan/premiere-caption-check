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

// Look only between exact anchors. An extra caption may occupy a gap,
// but it must not compete with another cue for either endpoint.
function shiftedPairs(x,y,shift) {
  if (!shift || !x.length || !y.length) return null;
  const ordered = rows => rows.every((r,k)=>r.text && (!k || rows[k-1].end<=r.start));
  if (!ordered(x) || !ordered(y)) return null;
  const pairs=[];
  let i=0,j=0;
  while (i<x.length && j<y.length) {
    const a=x[i], b=y[j];
    const start=a.start+shift, end=a.end+shift;
    if (end<=b.start) { i++; continue; }
    if (b.end<=start) { j++; continue; }
    const ds=Math.abs(start-b.start), de=Math.abs(end-b.end);
    const shorter=Math.min(end-start,b.end-b.start);
    // Any competing overlap, or two changed endpoints, invalidates
    // the shortcut for the whole window. Fall back to ordered matching.
    if ((ds && de) || Math.max(ds,de)>Math.min(250,shorter/4) ||
        (i+1<x.length && x[i+1].start+shift<b.end) ||
        (j+1<y.length && y[j+1].start<end)) return null;
    pairs.push([i++,j++]);
  }
  return pairs.length ? pairs : null;
}

// Each group must fill its own span.
// Keep word boundaries (including Korean spacing) and all punctuation.
function group(x,y,shift,ordered) {
  if (Math.min(x.length,y.length)!==1 || Math.max(x.length,y.length)<2) return null;
  const split=x.length===1, parts=split?y:x, whole=split?x[0]:y[0];
  const clean=r=>r.text.trim().replace(/\s+/gu,' ');
  if (parts.some(r=>!clean(r)) || parts.map(clean).join(' ')!==clean(whole)) return null;
  const startMs=y[0].start-x[0].start;
  const endMs=y[y.length-1].end-x[x.length-1].end;
  if (!ordered) return {type:'review',reason:'timeline_order_or_overlap'};
  if (startMs!==shift || endMs!==shift) return {type:'review',reason:'outer_timing'};
  if (parts.some((r,k)=>k && parts[k-1].end!==r.start))
    return {type:'review',reason:'internal_gap'};
  return {type:split?'split':'merge',startMs,endMs};
}

// Ordered, non-overlapping cues allow a linear sweep. A shared start and
// matching outer end isolate a group even when the next cue also changed.
function* spans(a,b,i,j,p,q,shift) {
  while (i<p && j<q) {
    const delta=a[i].start+shift-b[j].start;
    if (delta<0) { i++; continue; }
    if (delta>0) { j++; continue; }
    const end=Math.max(a[i].end+shift,b[j].end);
    const u=i,v=j;
    while (i<p && a[i].end+shift<=end) i++;
    while (j<q && b[j].end<=end) j++;
    if (a[i-1].end+shift!==end || b[j-1].end!==end || (i===u+1 && j===v+1)) continue;
    const match=group(a.slice(u,i),b.slice(v,j),shift,true);
    if (match) yield [u,v,{...match,before:u+1,beforeEnd:i,after:v+1,afterEnd:j}];
  }
}

// Check the remaining many-to-many window only after extracting individual
// splits and merges. Keep text edits, whitespace-only edits and retiming separate.
function resegment(x,y,shift) {
  const words=rows=>rows.map(r=>r.text.trim().replace(/\s+/gu,' '));
  const left=words(x),right=words(y);
  if (left.includes('') || right.includes('')) return null;
  if (left.length===right.length && left.every((line,k)=>line===right[k])) return null;
  if (left.join(' ')!==right.join(' ')) return null;
  const startMs=y[0].start-x[0].start, endMs=y.at(-1).end-x.at(-1).end;
  if (startMs!==shift || endMs!==shift) return {type:'review',reason:'outer_timing'};
  const gap=rows=>rows.some((r,k)=>k && rows[k-1].end!==r.start);
  if (gap(x) || gap(y)) return {type:'review',reason:'internal_gap'};
  return {type:'resegment',startMs,endMs};
}

function describeReviews(report) {
  const reasons={};
  for (const item of report.changes) {
    if (item.type!=='review') continue;
    // The baseline matcher only emits review at its matrix size limit.
    item.reason ??= 'alignment_limit';
    reasons[item.reason]=(reasons[item.reason]||0)+1;
  }
  report.reviewReasons=reasons;
  return report;
}

// Format elapsed SRT time without wrapping at midnight.
function stamp(ms) {
  const pad=(n,width=2)=>String(n).padStart(width,'0');
  return pad(Math.floor(ms/3600000))+':'+pad(Math.floor(ms/60000)%60)+':'+
    pad(Math.floor(ms/1000)%60)+','+pad(ms%1000,3);
}

function timeRange(rows,first,last,includeGaps) {
  if (first==null) return null;
  let start=Infinity,end=-Infinity;
  const gaps=[];
  for (let i=first-1;i<(last??first);i++) {
    if (includeGaps && i>=first && rows[i].start>rows[i-1].end) {
      const from=rows[i-1].end,to=rows[i].start;
      gaps.push({afterCue:i,start:stamp(from),end:stamp(to),durationMs:to-from});
    }
    start=Math.min(start,rows[i].start);
    end=Math.max(end,rows[i].end);
  }
  const range={start:stamp(start),end:stamp(end)};
  if (gaps.length) range.gaps=gaps;
  return range;
}

// With sorted starts, the greatest earlier end and the next start tell us
// whether each cue touches an overlap. Prefix counts make range checks O(1).
function timeline(rows,details) {
  const conflicts=new Uint32Array(rows.length+1);
  const partners=details ? new Int32Array(rows.length).fill(-1) : null;
  let latestEnd=0,latestIndex=-1;
  for (let k=0;k<rows.length;k++) {
    const {start,end}=rows[k];
    if (k && start<rows[k-1].start) {
      return {
        safe:()=>false,
        explain:()=>({kind:'order',cues:[k,k+1],
          previousStart:stamp(rows[k-1].start),currentStart:stamp(start)})
      };
    }
    let partner=-1;
    if (start<latestEnd) partner=latestIndex;
    else if (k+1<rows.length && end>rows[k+1].start) partner=k+1;
    if (partners) partners[k]=partner;
    conflicts[k+1]=conflicts[k]+Number(partner!==-1);
    if (end>latestEnd) {latestEnd=end;latestIndex=k;}
  }
  return {
    safe:(from,to)=>conflicts[to]===conflicts[from],
    explain(first,last=first) {
      for (let k=first-1;k<last;k++) {
        const other=partners[k];
        if (other<0) continue;
        const u=Math.min(k,other),v=Math.max(k,other);
        const start=rows[v].start,end=Math.min(rows[u].end,rows[v].end);
        return {kind:'overlap',cues:[u+1,v+1],start:stamp(start),end:stamp(end),durationMs:end-start};
      }
    }
  };
}

function diff(before,after,{groups=false,times=false}={}) {
  const a = cues(before), b = cues(after);
  function finish(report) {
    if (times) for (const row of report.changes) {
      const includeGaps=row.reason==='internal_gap' || row.reason==='outer_timing';
      row.beforeTime=timeRange(a,row.before,row.beforeEnd,includeGaps);
      row.afterTime=timeRange(b,row.after,row.afterEnd,includeGaps);
      if (row.reason==='outer_timing') {
        // Group review ranges are inclusive and ordered. Keep observed changes
        // separate from deviations relative to the inferred export offset.
        const startMs=b[row.after-1].start-a[row.before-1].start;
        const endMs=b[row.afterEnd-1].end-a[row.beforeEnd-1].end;
        row.edges={
          startMs,endMs,offsetMs:shift,
          residualStartMs:startMs-shift,residualEndMs:endMs-shift,
          durationChangeMs:endMs-startMs
        };
      }
      if (row.reason==='timeline_order_or_overlap') {
        const leftConflict=timelineA.explain(row.before,row.beforeEnd);
        const rightConflict=timelineB.explain(row.after,row.afterEnd);
        if (leftConflict) row.beforeConflict=leftConflict;
        if (rightConflict) row.afterConflict=rightConflict;
      }
    }
    return groups ? describeReviews(report) : report;
  }
  const shift = offset(a,b);
  const timelineA=groups && timeline(a,times), timelineB=groups && timeline(b,times);
  const allowGroups=(i,j,p,q)=>groups && timelineA.safe(i,p) && timelineB.safe(j,q);
  const key = (r,d) => (r.start+d)+','+(r.end+d)+':'+r.text;
  const left = unique(a,r=>key(r,shift)), right = unique(b,r=>key(r,0));
  const anchors = [];
  for (const [id,i] of left) {
    const j = right.get(id);
    if (i < 0 || !(j >= 0)) continue;
    // A reorder invalidates the ordered time-anchor shortcut.
    if (anchors.length && anchors[anchors.length-1][1] >= j) {
      const report=compareWindow(before,after);
      if(groups) Object.assign(report.counts,{split:0,merge:0,resegment:0});
      return finish(report);
    }
    anchors.push([i,j]);
  }

  const counts = {unchanged:0,added:0,removed:0,text:0,timing:0,both:0,review:0};
  if(groups) Object.assign(counts,{split:0,merge:0,resegment:0});
  const changes = [];
  let i=0,j=0;
  // When one identical occurrence disappears, selecting a particular copy
  // would imply a precision the timestamps and text do not support.
  function duplicateReview(x,y,firstA,firstB) {
    const detailed=groups && times;
    const balance=new Map();
    for (const [k,r] of x.entries()) {
      const id=key(r,shift);
      const pair=balance.get(id) || {m:0,n:0};
      pair.m++;
      if (detailed) (pair.left ??= []).push(firstA+k);
      balance.set(id,pair);
    }
    for (const [k,r] of y.entries()) {
      const pair=balance.get(key(r,0));
      if (!pair) continue;
      pair.n++;
      if (detailed) (pair.right ??= []).push(firstB+k);
    }
    const duplicates=[];
    const side=(positions,rows)=>{
      const cue=rows[positions[0]-1];
      return {cues:positions,count:positions.length,start:stamp(cue.start),end:stamp(cue.end)};
    };
    for (const pair of balance.values()) {
      if (!pair.n || pair.m===pair.n) continue;
      if (!detailed) return groups ? {reason:'duplicate_timing'} : {};
      duplicates.push({before:side(pair.left,a),after:side(pair.right,b)});
    }
    return duplicates.length ? {reason:'duplicate_timing',duplicates} : null;
  }
  const source = rows => rows.map(r=>r.raw).join('\n\n');
  const boundaries=[];
  function addResidual(p,q) {
    if (p-i>1 && q-j>1 && allowGroups(i,j,p,q)) {
      const match=resegment(a.slice(i,p),b.slice(j,q),shift);
      if (match) {
        boundaries.push([i,j,{...match,before:i+1,beforeEnd:p,after:j+1,afterEnd:q}]);
        return;
      }
    }
    if (shift && i<p && j<q) {
      const pairs=shiftedPairs(a.slice(i,p),b.slice(j,q),shift);
      if (pairs) for (const [u,v] of pairs) boundaries.push([i+u,j+v]);
    }
  }
  for (const [p,q] of [...anchors,[a.length,b.length]]) {
    if (i<p && j<q && allowGroups(i,j,p,q)) {
      for (const [u,v,span] of spans(a,b,i,j,p,q,shift)) {
        addResidual(u,v);
        boundaries.push([u,v,span]);
        i=span.beforeEnd;
        j=span.afterEnd;
      }
    }
    addResidual(p,q);
    boundaries.push([p,q]);
    i=p+1; j=q+1;
  }
  i=0; j=0;
  for (const [p,q,span] of boundaries) {
    if (i < p && j < q) {
      const x=a.slice(i,p), y=b.slice(j,q);
      const match=groups && group(x,y,shift,allowGroups(i,j,p,q));
      const duplicate=!match && duplicateReview(x,y,i+1,j+1);
      if (match) {
        counts[match.type]++;
        changes.push({...match,before:i+1,beforeEnd:p,after:j+1,afterEnd:q});
      } else if (duplicate) {
        counts.review++;
        changes.push({type:'review',...duplicate,before:i+1,beforeEnd:p,after:j+1,afterEnd:q});
      } else {
        const part = compareWindow(source(x),source(y));
        for (const name of Object.keys(counts)) counts[name] += part.counts[name] ?? 0;
        for (const item of part.changes) {
          for (const field of ['before','beforeEnd']) if (item[field]!=null) item[field]+=i;
          for (const field of ['after','afterEnd']) if (item[field]!=null) item[field]+=j;
          changes.push(item);
        }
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
    if (span) {
      counts[span.type]++;
      changes.push(span);
      i=span.beforeEnd;
      j=span.afterEnd;
      continue;
    }
    if (p===a.length) break;
    const startMs=b[q].start-a[p].start, endMs=b[q].end-a[p].end;
    const moved=startMs!==0 || endMs!==0;
    const type=a[p].text===b[q].text ? (moved?'timing':'unchanged') : (moved?'both':'text');
    counts[type]++;
    if (type!=='unchanged') changes.push({type,before:p+1,after:q+1,startMs,endMs});
    i=p+1;
    j=q+1;
  }
  const report={before:a.length,after:b.length,counts,changes};
  return finish(report);
}
module.exports={diff};

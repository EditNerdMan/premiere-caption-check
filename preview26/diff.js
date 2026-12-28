'use strict';
const {inspectCaptions} = require('./audit.js');

// Cue numbers in reports are one-based file positions. SRT IDs may be renumbered.
function parse(source) {
  if (/[\u0000\uFFFD]/.test(source)) throw Error('Invalid UTF-8');
  const rows = inspectCaptions(source, 12);
  const blocks = source.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n').trim().split(/\n[ \t]*\n+/);
  return rows.map((r,i) => {
    if (r.start === undefined) throw Error('Invalid timing at cue '+(i+1));
    const lines = blocks[i].trim().split('\n');
    const text = lines.slice(/^\d+$/.test(lines[0].trim()) ? 2 : 1).join('\n').normalize('NFC');
    return {n:i+1, start:r.start, end:r.end, text};
  });
}

// Unique unchanged lines in increasing order divide long programs into small edit windows.
function anchors(a,b) {
  function index(rows) {
    const m = new Map();
    rows.forEach((r,i) => {if (r.text) m.set(r.text, m.has(r.text) ? -1 : i);});
    return m;
  }
  const left=index(a), right=index(b), tails=[];
  a.forEach((r,i) => {
    const j=right.get(r.text);
    if (left.get(r.text)!==i || !(j>=0)) return;
    let lo=0, hi=tails.length;
    while (lo<hi) {
      const mid=(lo+hi)>>1;
      if (tails[mid].j<j) lo=mid+1;
      else hi=mid;
    }
    tails[lo]={i,j,prev:tails[lo-1]};
  });
  const chain=[];
  for(let p=tails[tails.length-1];p;p=p.prev) chain.push([p.i,p.j]);
  return chain.reverse();
}

function diff(before,after) {
  const a=parse(before), b=parse(after), changes=[];
  const counts={unchanged:0,added:0,removed:0,text:0,timing:0,both:0,review:0};
  function emit(type,x,y) {
    counts[type]++;
    if(type==='unchanged') return;
    const item={type,before:x?x.n:null,after:y?y.n:null};
    if(x && y) {
      item.startMs=y.start-x.start;
      item.endMs=y.end-x.end;
    }
    changes.push(item);
  }
  function pair(x,y) {
    const moved=x.start!==y.start || x.end!==y.end;
    emit(x.text===y.text ? (moved?'timing':'unchanged') : (moved?'both':'text'),x,y);
  }
  function gap(x,y) {
    const m=x.length,n=y.length;
    if(!m || !n) {
      x.forEach(v=>emit('removed',v,null));
      y.forEach(v=>emit('added',null,v));
      return;
    }
    if(m===n && x.every((u,k)=>u.start===y[k].start && u.end===y[k].end && u.text===y[k].text)) {
      counts.unchanged+=m;
      return;
    }
    // Never allocate a full 10k x 10k table or guess alignment across a rewrite.
    if(m*n>250000) {
      counts.review++;
      changes.push({type:'review',before:x[0].n,beforeEnd:x[m-1].n,after:y[0].n,afterEnd:y[n-1].n});
      return;
    }
    const width=n+1, costs=new Uint32Array((m+1)*width), step=new Uint8Array(costs.length);
    for(let i=1;i<=m;i++) costs[i*width]=i*100;
    for(let j=1;j<=n;j++) costs[j]=j*100;
    for(let i=1;i<=m;i++) for(let j=1;j<=n;j++) {
      const u=x[i-1],v=y[j-1],k=i*width+j;
      const delta=Math.abs(u.start-v.start)+Math.abs(u.end-v.end);
      const overlap=u.start<v.end && v.start<u.end;
      const penalty=u.text===v.text ? Math.min(90,Math.ceil(delta/20))
        : overlap ? 110+Math.min(75,Math.ceil(delta/40)) : 210;
      const match=costs[k-width-1]+penalty,del=costs[k-width]+100,add=costs[k-1]+100;
      costs[k]=Math.min(match,del,add);
      step[k]=costs[k]===match?1:costs[k]===del?2:3;
    }
    const ops=[];
    let i=m,j=n;
    while(i||j) {
      const action=!i?3:!j?2:step[i*width+j];
      if(action===1) ops.push([x[--i],y[--j]]);
      else if(action===2) ops.push([x[--i],null]);
      else ops.push([null,y[--j]]);
    }
    for(const [u,v] of ops.reverse()) {
      if(u&&v) pair(u,v);
      else emit(u?'removed':'added',u,v);
    }
  }
  let i=0,j=0;
  for(const [p,q] of [...anchors(a,b),[a.length,b.length]]) {
    gap(a.slice(i,p),b.slice(j,q));
    if(p<a.length) pair(a[p],b[q]);
    i=p+1;j=q+1;
  }
  return {before:a.length,after:b.length,counts,changes};
}
module.exports={diff};

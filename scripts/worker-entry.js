// Run as a dedicated worker. No source text or exception details leave it.
self.onmessage=event=>{
  try {
    const {before,after,language,view='all'}=event.data;
    if (!['ko','en'].includes(language) || !['all','review','summary'].includes(view))
      throw Error();
    for (const source of [before,after]) {
      if (typeof source!=='string' || !source.length || source.length>2000000 ||
          new TextEncoder().encode(source).length>2000000) throw Error();
    }
    const result=engine.diff(before,after,{groups:true,times:view!=='summary'});
    if (view==='review') result.changes=result.changes.filter(c=>c.type==='review');
    if (view==='summary') delete result.changes;
    const text=report.renderReport(result,language,view==='review');
    self.postMessage({ok:true,counts:result.counts,text});
  } catch {
    self.postMessage({ok:false});
  }
};

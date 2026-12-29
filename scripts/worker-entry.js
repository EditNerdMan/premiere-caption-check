// Run as a dedicated worker. No source text or exception details leave it.
self.onmessage=event=>{
  try {
    const {before,after,intermediate,language,view='all'}=event.data;
    if (!['ko','en'].includes(language) || !['all','review','summary'].includes(view))
      throw Error();
    const staged=intermediate!==undefined;
    const inputs=staged?[before,intermediate,after]:[before,after];
    for (const source of inputs) {
      if (typeof source!=='string' || !source.length || source.length>2000000 ||
          new TextEncoder().encode(source).length>2000000) throw Error();
    }
    const results=inputs.slice(1).map((right,index)=>{
      const result=engine.diff(inputs[index],right,{groups:true,times:view!=='summary'});
      if (view==='review') result.changes=result.changes.filter(c=>c.type==='review');
      if (view==='summary') delete result.changes;
      return result;
    });
    if(staged) {
      const text=report.renderStages(results,language,view==='review');
      self.postMessage({ok:true,stages:results.map(r=>r.counts),text});
    } else {
      const text=report.renderReport(results[0],language,view==='review');
      self.postMessage({ok:true,counts:results[0].counts,text});
    }
  } catch {
    self.postMessage({ok:false});
  }
};

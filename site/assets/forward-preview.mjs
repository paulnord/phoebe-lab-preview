const phases=Array.from({length:513},(_,i)=>i/512-.5);

// Only the first asset load is asynchronous. A warm slider event draws its own prediction in the same frame as Classic.
export function createForwardPreview(onReady) {
  const curves=new Map(), loads=new Map();
  let runtime, opening, awaiting, selected=null, key=null, curve=null, error='';
  function prepare(model) {
    if (!opening) {
      opening=import('../experiment/four-preview/network.mjs').then(m=>m.openPreviews()).then(r=>runtime=r)
        .catch(e=>{opening=null;throw e;});
    }
    if (!loads.has(model)) {
      const task=opening.then(r=>r.load(model)).catch(e=>{loads.delete(model);throw e;});
      loads.set(model,task);
    }
    return loads.get(model);
  }
  function warm() {
    for (const model of ['dense','wide','deep','circular']) prepare(model).catch(()=>{});
  }
  if (typeof requestIdleCallback==='function') requestIdleCallback(warm,{timeout:2500});
  else setTimeout(warm,250);

  function evaluate(payload) {
    const x=runtime.encode(payload.parameters,payload.quality,payload.passband);
    const flux=runtime.forward(payload.model,x);
    if (flux.length!==512 || !flux.every(v=>Number.isFinite(v)&&v>0)) throw Error('Invalid normalized flux for these settings.');
    // Index 256 of the model grid is −0.5 on the display. Repeat the endpoint only to close the chart.
    const values=phases.map((_,i)=>flux[(i+256)%512]);
    curve={phases,model:values,learnedModel:payload.model,previewConfidence:'caution'};
    curves.set(key,curve);
    if (curves.size>24) curves.delete(curves.keys().next().value);
  }
  return {
    update(payload) {
      const next=payload && JSON.stringify(payload);
      if (next!==key) {
        key=next; selected=payload?.model??null; curve=curves.get(key)??null; error='';
        if (payload && !curve && !runtime?.models.has(selected)) {
          const model=selected;
          const task=prepare(model);
          if (awaiting!==task) {
            awaiting=task;
            task.then(()=>{if (awaiting===task && selected===model) onReady();},err=>{
              if (awaiting===task && selected===model) {error=err.message;onReady();}
            });
          }
        }
      }
      if (payload && !curve && !error && runtime?.models.has(selected)) {
        try {evaluate(payload);} catch(err) {error=err.message;}
      }
      return {curve,error};
    }
  };
}

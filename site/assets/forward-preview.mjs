// A single in-flight request coalesces slider edits. Only the current physical design may be drawn.
export function createForwardPreview(endpoint, onReady) {
  const cache = new Map();
  let desired = null, timer = null, busy = false, result = null, failure = '';

  async function run() {
    if (busy || !desired || result || failure) return;
    const request = desired;
    busy = true;
    try {
      const response = await fetch(new URL('preview', endpoint), {
        method: 'POST', headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(request.payload), signal: AbortSignal.timeout(30000)
      });
      const data = await response.json();
      if (!response.ok) throw Error(data.error || 'The preview request failed.');
      if (data.model !== request.payload.model || data.passband !== 'Johnson:V' ||
          data.phase_zero !== 't0_supconj' || data.phases?.length !== 512 || data.flux?.length !== 512 ||
          !data.phases.every((v,i)=>v===i/512-.5) || !data.flux.every(v=>Number.isFinite(v)&&v>0))
        throw Error('The selected model returned an invalid phase curve.');
      // Add a closing point only to the display polyline for the existing chart and residual evaluator.
      const curve = {phases:[...data.phases,.5], model:[...data.flux,data.flux[0]],
                     learnedModel:data.model, previewConfidence:'caution'};
      cache.set(request.key, curve);
      if (cache.size>24) cache.delete(cache.keys().next().value);
      if (desired?.key === request.key) result=curve;
    } catch (error) {
      if (desired?.key === request.key) failure=error.message || 'The preview request failed.';
    } finally {
      busy=false;
      onReady();
      if (desired && !result && !failure) schedule();
    }
  }
  function schedule() {
    clearTimeout(timer);
    timer=setTimeout(run,70);
  }
  return {
    update(payload) {
      const key=payload && JSON.stringify(payload);
      if (key !== (desired?.key ?? null)) {
        desired=payload ? {key,payload} : null;
        result=cache.get(key) || null;
        failure='';
        clearTimeout(timer);
        if (desired && !result && !busy) schedule();
      }
      return {curve:result, error:failure};
    }
  };
}

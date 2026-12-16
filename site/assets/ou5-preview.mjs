import {exposureMean} from './cadence.mjs';
import {ou5Band} from './passband.mjs';

const root=new URL('../experiment/ou5/',import.meta.url);
const phases=Object.freeze(Array.from({length:513},(_,i)=>i/512-.5));
const equal=(a,b)=>typeof b==='number'?Number.isFinite(a)&&Math.abs(a-b)<1e-12:a===b;

async function fetchAsset(name) {
  const r=await fetch(new URL(name,root));
  if(!r.ok)throw Error('Unable to load Ou 5 preview file '+name);
  return r;
}

export function ou5Previews(changed) {
  const ready=new Map(), pending=new Set(), failed=new Set();
  let index;
  async function prepare(band){
    if(ready.has(band)||pending.has(band))return;
    pending.add(band);
    failed.delete(band);
    try{
      index??=await (await fetchAsset('manifest.json')).json();
      const file=index.bands[band];
      if(!file)throw Error('No validated Ou 5 asset for '+band);
      const raw=await (await fetchAsset(file.name)).arrayBuffer();
      const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),
        x=>x.toString(16).padStart(2,'0')).join('');
      if(hash!==file.sha256||raw.byteLength!==file.count*512*4)
        throw Error('Ou 5 preview checksum failed for '+band);
      ready.set(band,new Float32Array(raw));
    }catch(e){
      failed.add(band);
      console.warn('Ou 5 preview unavailable',e);
    }finally{
      pending.delete(band);
      changed(band);
    }
  }
  function curve(dataset,p,band){
    const source=ou5Band(dataset);
    if(!source||!ready.has(band)||p.contact||p.semidetached||p.omega!==90)return null;
    return previewSample(index,ready.get(band),source,p,band);
  }
  function note(band){
    if(pending.has(band))return 'Loading Ou 5 preview…';
    if(failed.has(band))return 'Preview file unavailable · native PHOEBE only';
    return 'Outside the Ou 5 preview range · release for native PHOEBE';
  }
  return {prepare,curve,note};
}

export function previewSample(index,values,source,p,band){
  const grid=index.presets[source];
  if(!grid||!index.bands[band])return null;
  const a=grid.angles, i=p.inclination;
  if(!Number.isFinite(i)||i<a[0]-1e-12||i>a[a.length-1]+1e-12||
     !Object.entries(grid.fixed).every(([k,v])=>equal(p[k],v)))return null;
  const nearest=a.reduce((j,x,k)=>Math.abs(x-i)<Math.abs(a[j]-i)?k:j,0);
  const start=512*(grid.offset+nearest);
  const model=Array.from(values.subarray(start,start+512));
  if(model.length!==512||model.some(y=>!(Number.isFinite(y)&&y>0)))return null;
  model.push(model[0]);
  return {phases,model,passband:band,ou5Preview:true,previewConfidence:'caution',
          sampleInclination:a[nearest],nearestSample:!equal(i,a[nearest])};
}

// Photometry only enters here, after retrieval of the synthetic native curve.
// The line is instantaneous. Each residual uses its own exposure and the same
// single out-of-eclipse magnitude offset as the exact WFC comparison.
export function compareOu5(curve,obs,period){
  if(!curve||!obs.exposures||!obs.magSigma)return null;
  const average=exposureMean(curve,period);
  if(!average)return null;
  const at=obs.phase.map((t,i)=>average(t,obs.exposures[i]));
  let total=0,offset=0,n=0;
  for(let i=0;i<at.length;i++){
    if(!Number.isFinite(at[i])||at[i]<=0)return null;
    const t=Math.abs(obs.phase[i]);
    if(t<=.07||t>=.43)continue;
    const weight=1/obs.magSigma[i]**2;
    offset+=weight*Math.log(obs.flux[i]/at[i]);
    total+=weight;
    n++;
  }
  const scale=Math.exp(offset/total);
  if(n<2||!(scale>0&&Number.isFinite(scale)))return null;
  const predicted=at.map(y=>scale*y);
  return {...curve,model:curve.model.map(y=>scale*y),
    comparison:{...obs,model_at_data:predicted,residual:predicted.map((y,i)=>obs.flux[i]-y)}};
}

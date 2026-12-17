import {previewDownload} from './preview-download.mjs';
import {exposureMean} from './cadence.mjs';
import {ou5Band} from './passband.mjs';
import {geometryPhysicalReason} from '../experiment/preview-confidence.mjs';

const root=new URL('../experiment/ou5/',import.meta.url);
const phases=Object.freeze(Array.from({length:513},(_,i)=>i/512-.5));
const equal=(a,b)=>typeof b==='number'?Number.isFinite(a)&&Math.abs(a-b)<1e-12:a===b;

async function fetchAsset(name,request=fetch) {
  const r=await request(new URL(name,root));
  if(!r.ok)throw Error('Unable to load Ou 5 preview file '+name);
  return r;
}

export function ou5Previews(changed,progress) {
  const entries=new Map();
  let index;
  function select(band,retry=false){
    const existing=entries.get(band);
    if(existing && !(retry && existing.failed))return existing;
    const entry=previewDownload(async request=>{
      index??=await (await fetchAsset('manifest.json')).json();
      const file=index.bands[band];
      if(!file)throw Error('No validated Ou 5 asset for '+band);
      const raw=await (await fetchAsset(file.name,request)).arrayBuffer();
      const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',raw)),
        x=>x.toString(16).padStart(2,'0')).join('');
      if(hash!==file.sha256||raw.byteLength!==file.count*512*4)
        throw Error('Ou 5 preview checksum failed for '+band);
      return new Float32Array(raw);
    },progress,retry);
    entries.set(band,entry);
    entry.promise.then(()=>changed(band));
    return entry;
  }
  function curve(dataset,p,band){
    const source=ou5Band(dataset), values=entries.get(band)?.value;
    if(!source||!values)return null;
    return previewSample(index,values,source,p,band);
  }
  function note(band,dataset,p){
    const entry=entries.get(band);
    if(entry?.failed)return 'Preview file unavailable · native PHOEBE only';
    if(entry && !entry.value)return 'Loading Ou 5 preview…';
    const local=index?.bands[band]?.local;
    if(local && p && ou5Band(dataset)===band){
      const release=' · release for native PHOEBE';
      if(!p.distortion||!p.irradiation)return 'Ou 5 preview requires tides and heating'+release;
      if(!bracket(local.angles,p.inclination))return 'Preview inclination 77.1°–87.1°'+release;
      if(p.eccentricity>local.eccentric.step)return 'Preview eccentricity up to '+local.eccentric.step+release;
      for(const [key,axis] of Object.entries(local.controls)){
        if(p[key]>=axis.low && p[key]<=axis.high)continue;
        const name={primary_mass:'primary mass',mass_ratio:'mass ratio',primary_teff:'primary temperature',
          temperature_ratio:'temperature ratio',radius_primary:'R₁/a',radius_secondary:'R₂/a',
          hot_efficiency:'heating efficiency',hot_loghefrac:'helium abundance'}[key]??key;
        return 'Preview '+name+' '+Number(axis.low.toPrecision(5))+' to '+Number(axis.high.toPrecision(5))+release;
      }
    }
    return 'Outside the Ou 5 preview range · release for native PHOEBE';
  }
  return {select,prepare:band=>select(band,true).promise,curve,note};
}

// Interpolate the original dense inclination track. At each sampled angle
// PHOEBE also supplied paired changes around the same 600-triangle binary.
// Add their log flux ratios so the curve stays positive and continuous.
function bracket(a,x){
  const hi=a.findIndex(v=>v>=x-1e-12);
  if(hi<0||x<a[0]-1e-12)return null;
  if(equal(x,a[hi]))return [hi,hi,0];
  return [hi-1,hi,(x-a[hi-1])/(a[hi]-a[hi-1])];
}

function localSample(grid,local,values,p,band){
  const inc=p.inclination, position=bracket(local.angles,inc);
  if(!position || !Number.isFinite(p.omega))return null;
  const e=p.eccentricity, ecc=local.eccentric;
  if(!Number.isFinite(e)||e<0||e>ecc.step)return null;
  const changes=[];
  for(const [key,base] of Object.entries(grid.fixed)){
    if(key==='eccentricity'||equal(p[key],base))continue;
    const axis=local.controls[key], value=p[key];
    if(!axis||!Number.isFinite(value)||value<axis.low-1e-12||value>axis.high+1e-12)return null;
    const delta=value-base, lo=axis.low-base, hi=axis.high-base;
    // Three-point interpolation with an asymmetric upper heating limit.
    changes.push([axis.minus,delta*(delta-hi)/(lo*(lo-hi))],
                 [axis.plus,delta*(delta-lo)/(hi*(hi-lo))]);
  }
  const [i,k,t]=position;
  const interpolated=i!==k || changes.length>0 || e!==0;
  // Preserve the original saved sample when the binary is untouched.
  const archived=interpolated ? -1 : grid.angles.indexOf(local.angles[i]);
  const start=512*(archived>=0 ? grid.offset+archived : local.rows[i]), end=local.rows[k]*512;
  const model=Array.from(values.subarray(start,start+512),(y,j)=>y+t*(values[end+j]-y));
  const shift=new Float64Array(512);
  function respond(angles,center,terms){
    const [lo,hi,f]=bracket(angles,inc);
    for(const [a,w] of [[lo,1-f],[hi,f]]){
      if(!w)continue;
      const base=512*(Array.isArray(center)?center[a]:center+a);
      for(const [offset,scale] of terms){
        const other=512*(offset+a);
        for(let j=0;j<512;j++)shift[j]+=w*scale*Math.log(values[other+j]/values[base+j]);
      }
    }
  }
  if(changes.length)respond(local.anchors,local.center,changes);
  if(e){
    const w=p.omega*Math.PI/180;
    const s=e*Math.sin(w)/ecc.step,c=e*Math.cos(w)/ecc.step;
    respond(ecc.angles,ecc.center,[
      [ecc.sin,s*(s+1)/2],[ecc.negative_sin,s*(s-1)/2],
      [ecc.cos,c*(c+1)/2],[ecc.negative_cos,c*(c-1)/2]
    ]);
  }
  if(interpolated)for(let j=0;j<512;j++)model[j]*=Math.exp(shift[j]);
  if(model.length!==512||model.some(y=>!(Number.isFinite(y)&&y>0)))return null;
  model.push(model[0]);
  return {phases,model,passband:band,ou5Preview:true,previewConfidence:'caution',
          interpolated,nearestSample:false,sampleInclination:inc};
}

export function previewSample(index,values,source,p,band){
  const grid=index.presets[source];
  const file=index.bands[band];
  if(!grid||!file||p.contact||p.semidetached||geometryPhysicalReason(p))return null;
  if(source===band && file.local)return localSample(grid,file.local,values,p,band);
  if(p.omega!==90)return null;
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

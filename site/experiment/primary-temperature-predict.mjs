// Display only. Native grids interpolate only T1 and inclination; all other
// physically relevant coordinates must match the simulated system.
import {geometryPhysicalReason} from './preview-confidence.mjs';
import {inputFor, makeReferenceBase, modeOf} from './observed-range-predict.mjs';

const common=['contact','semidetached','period','primary_mass','mass_ratio','temperature_ratio','irradiation'];
function keys(p) {
 const mode=modeOf(p);
 return [...common,...(mode==='contact' ? ['fillout_factor','eccentricity']
 : mode==='detached' ? ['distortion','radius_primary','radius_secondary','eccentricity',...(p.eccentricity?['omega']:[])]
 : ['donor','eccentricity',p.donor==='primary'?'radius_secondary':'radius_primary'])];
}
const same=(a,b,ks)=>ks.every(k=>typeof a[k]==='number' && typeof b[k]==='number'
 ? Math.abs(a[k]-b[k])<=1e-9*Math.max(1,Math.abs(a[k])) : a[k]===b[k]);
const inside=(x,a)=>Number.isFinite(x)&&a[0]<=x&&x<=a.at(-1);
function bracket(x,axis) {
 let j=0;
 while(j<axis.length-2&&x>axis[j+1])j++;
 return [j,(x-axis[j])/(axis[j+1]-axis[j])];
}
const normalize=values=>{
 if(values.some(v=>!Number.isFinite(v)||v<=0)) return null;
 const median=values.slice().sort((a,b)=>a-b)[values.length>>1];
 return values.map(v=>v/median);
};
export function makePrimaryTemperaturePredictor(spec) {
 const count=spec.phases, phases=Array.from({length:count},(_,j)=>j/(count-1)-.5);
 const tracks=spec.tracks.map(track=>{
  const bytes=Uint8Array.from(atob(track.curves),v=>v.charCodeAt(0));
  if(bytes.length!==2*count*track.temperatures.length*track.inclinations.length)throw Error('Invalid primary temperature grid');
  return {...track,logT:track.temperatures.map(Math.log),data:new DataView(bytes.buffer)};
 });
 return p=>{
  if(geometryPhysicalReason(p))return null;
  const track=tracks.find(g=>inside(p.primary_teff,g.temperatures)&&inside(p.inclination,g.inclinations)&&same(p,g.fixed,keys(p)));
  if(!track)return null;
  const [j,ft]=bracket(Math.log(p.primary_teff),track.logT);
  const [k,fi]=bracket(p.inclination,track.inclinations);
  const value=(ti,ii,n)=>track.data.getUint16(2*((ti*track.inclinations.length+ii)*count+n),true)/50000;
  const model=normalize(phases.map((_,n)=>(1-ft)*((1-fi)*value(j,k,n)+fi*value(j,k+1,n))
                             +ft*((1-fi)*value(j+1,k,n)+fi*value(j+1,k+1,n))));
  return model ? {phases,model,primaryTemperatureTrack:true,previewConfidence:'caution',
                  surfaceMode:'Native temperature grid · '+track.name} : null;
 };
}

// Suggest the effect of T1 only after an exact curve is available at the same
// geometry and T2/T1. Use the change in the approximate Johnson V flux ratio,
// not the absolute spherical model; Roche shapes and other native features
// stay in the anchor. Not valid for varying irradiation, or a turnkey fit.
const discs=makeReferenceBase();
const reasonable=p=>inside(p.primary_teff,[4500,25000])&&
 inside(p.primary_teff*p.temperature_ratio,[3500,30000]);
export function temperatureFromCompleted(p,exact) {
 const old=exact?.parameters;
 if(!old || p.irradiation || old.primary_teff===p.primary_teff ||
    !reasonable(p) || !reasonable(old) || geometryPhysicalReason(p) ||
    !same(p,old,[...keys(p),'inclination']) ||
    !exact.phases?.length || exact.phases.length!==exact.model?.length)return null;
 const mode=modeOf(p);
 const reference=discs(mode,inputFor(mode,old),'geometric');
 const current=discs(mode,inputFor(mode,p),'geometric');
 if(!reference||!current)return null;
 const n=reference.length-1;
 const model=normalize(exact.phases.map((phase,j)=>{
  const index=Math.max(0,Math.min(n,(phase+.5)*n)), i=Math.min(n-1,Math.floor(index)), w=index-i;
  const a=(1-w)*reference[i]+w*reference[i+1], b=(1-w)*current[i]+w*current[i+1];
  return exact.model[j]*b/a;
 }));
 return model ? {phases:exact.phases,model,primaryTemperatureSketch:true,
                 previewConfidence:'outside',exploratory:true} : null;
}

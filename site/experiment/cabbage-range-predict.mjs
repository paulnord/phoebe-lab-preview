/* Synthetic PHOEBE training at catalog-guided coordinates; approximate display only. */
import {geom,makeReferenceBase,physicalReferenceFlux} from './observed-range-predict.mjs';
import {refineBetweenNodes} from './narrow-eclipse.mjs';
import {geometryPhysicalReason} from './preview-confidence.mjs';

export const modeFor=p=>p.contact?'contact':p.semidetached?'semi_'+p.donor:p.distortion?'detached':'sphere';
const lobe=q=>{const u=Math.cbrt(q);return .49*u*u/(.6*u*u+Math.log1p(u));};
export function physicalInput(mode,p){
 const q=p.mass_ratio;
 return {...p,shape:mode==='contact'?p.fillout_factor:mode==='semi_primary'?p.radius_secondary/lobe(q):mode==='semi_secondary'?p.radius_primary/lobe(1/q):0};
}
export const phases=Array.from({length:129},(_,j)=>j/128-.5);
const normalize=f=>{
 if(!f?.every(v=>Number.isFinite(v)&&v>0))return null;
 const m=f.slice().sort((a,b)=>a-b)[64];
 return f.map(v=>v/m);
};
const reference=makeReferenceBase(null);
export const baseCurve=(mode,p)=>reference(mode==='sphere'?'detached':mode,p,'physical');
// Broad atmosphere screen, not a verdict about whether the stars are physical.
export function atmosphereSupport(mode,p){
 const q=p.mass_ratio,m=p.primary_mass;
 const sep=4.2083*Math.cbrt(m*(1+q)*p.period**2);
 const [r1,r2]=geom(mode==='sphere'?'detached':mode,p);
 const logg=(mass,r)=>4.438+Math.log10(mass/(r*sep)**2);
 return Math.min(p.primary_teff,p.primary_teff*p.temperature_ratio)>=(mode==='sphere'?3500:3600)
   && Math.max(logg(m,r1),logg(m*q,r2))<=5.07;
}
export const features=(mode,p,variant)=>{
 const det=mode==='detached'||mode==='sphere';
 const [r,s]=geom(det?'detached':mode,p), a=p.inclination*Math.PI/180, w=p.omega*Math.PI/180;
 const t=p.primary_teff;
 // The first coordinates describe impact parameter, radius ratio, and actual V-band contrast.
 const contrast=Math.log(Math.expm1(26160/t)/Math.expm1(26160/(t*p.temperature_ratio)));
 const scale=variant==='photo'?.35:1;
 return [1.7*Math.cos(a), .85*Math.min(1.8,Math.cos(a)/(r+s)),
    .60*Math.log(r/s), 2.2*(r+s), .9*contrast, .45*Math.log(p.mass_ratio),
    (.22+.4*Number(mode==='contact'))*(p.shape??0), .31*scale*Math.log(p.period),
    .40*scale*Math.log(t/6000), .22*scale*Math.log(p.primary_mass/1.2),
    1.6*p.eccentricity*Math.cos(w),1.3*p.eccentricity*Math.sin(w)];
};
export function infer(mode,p,spec,{unlimited=false}={}){
 const x=features(mode,p,spec.variant);
 const d=spec.centers.map(c=>c.reduce((s,v,i)=>s+(v-x[i])**2,0));
 const distance=Math.sqrt(Math.min(...d));
 if(!unlimited&&distance>spec.maxDistance)return null;
 const base=baseCurve(mode,p);
 if(!base)return null;
 if(spec.kind==='base')return {model:base,distance};
 const k=d.map(v=>Math.exp(-spec.gamma*v));
 const signal=spec.signalScale==='sin2' ? Math.sin(p.inclination*Math.PI/180)**2 : 1;
 const model=normalize(base.map((v,j)=>(spec.kind==='flat'?1:v)+signal*k.reduce((a,w,i)=>a+w*spec.weights[i][j],0)));
 return model?{model,distance}:null;
}
export function makeCabbageRangePredictor(spec) {
 if(spec.schema!==1||spec.passband!=='Johnson:V')throw Error('Unexpected catalog preview model');
 // Keep the original cool neighborhood first; blend corrections where the
 // two independently validated neighborhoods overlap.
 const warmer=spec.warmPrimaryDonor ? makeCabbageRangePredictor(spec.warmPrimaryDonor) : null;
 const modes=Object.fromEntries(Object.entries(spec.modes).map(([mode,m])=>{
  if(m.kind==='base')return [mode,m];
  const raw=Uint8Array.from(atob(m.weights_f32le),x=>x.charCodeAt(0));
  if(raw.length!==4*m.centers.length*129)throw Error('Invalid catalog preview coefficients');
  const view=new DataView(raw.buffer);
  return [mode,{...m,weights:m.centers.map((_,i)=>Float32Array.from(phases,(_,j)=>view.getFloat32(4*(i*129+j),true)))}];
 }));
 const predict=raw=>{
  if(raw.irradiation!==false||geometryPhysicalReason(raw))return null;
  const mode=modeFor(raw),m=modes[mode];
  if(!m||(raw.eccentricity!==0&&(raw.contact||raw.semidetached)))return null;
  const p=physicalInput(mode,raw);
  if(Object.entries(m.bounds).some(([k,[a,b]])=>!Number.isFinite(p[k])||p[k]<a||p[k]>b)||
      (spec.blackbody ? (p.primary_teff*p.temperature_ratio<1800||p.primary_teff*p.temperature_ratio>16000)
        : (!atmosphereSupport(mode,p)||p.primary_teff*p.temperature_ratio>15000)))return null;
  const found=infer(mode,p,m);
  if(!found)return null;
  const guide=(mode==='sphere'||mode==='detached')&&m.kind==='residual'
    ? refineBetweenNodes(phases,found.model,p,physicalReferenceFlux('detached',p)) : null;
  return {phases,model:found.model,...guide,surfaceMode:mode==='sphere'?'spherical catalog range':mode==='detached'?'detached tides · catalog range':
    mode==='contact'?'contact · catalog range':mode==='semi_primary'?'semi-detached · primary-donor neighborhood':'semi-detached · catalog range',
    ...(spec.blackbody?{blackbodyGuide:true}:{}),
    catalogRange:true,previewConfidence:'outside',exploratory:true};
 };
 if(!warmer)return predict;
 return raw=>{
  const cool=predict(raw),warm=warmer(raw);
  if(!cool || !warm)return cool ?? warm;
  const lo=spec.warmPrimaryDonor.modes.semi_primary.bounds.primary_teff[0];
  const hi=spec.modes.semi_primary.bounds.primary_teff[1];
  const t=Math.max(0,Math.min(1,(raw.primary_teff-lo)/(hi-lo)));
  const w=t*t*(3-2*t);
  return {...cool,model:normalize(cool.model.map((x,i)=>x*(1-w)+warm.model[i]*w))};
 };
}

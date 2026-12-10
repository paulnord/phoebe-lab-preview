/* Display only. Ranges and numerical guards come from native PHOEBE validation. */
import {eccentricOrbit} from './eccentric-orbit.mjs';
import {overlap,makeDiscModel} from './discs.mjs';

const REF_M=1.2,REF_T=6300;
const lobe=q=>{const x=Math.cbrt(q);return .49*x*x/(.6*x*x+Math.log1p(x));};
const n=128;
const phases=Array.from({length:n+1},(_,j)=>j/n-.5);
const normalized=curve=>{
 const s=curve.slice().sort((a,b)=>a-b),m=s[s.length>>1];
 return Number.isFinite(m)&&m>0?curve.map(v=>v/m):null;
};
export function modeOf(p){
 return p.contact?'contact':p.semidetached?'semi_'+p.donor:'detached';
}
function nativeLobes(q,table) {
 if(!table?.length || q<table[0][0] || q>table.at(-1)[0])return [lobe(1/q),lobe(q)];
 let a=0,b=table.length-1;
 while(b-a>1){const i=(a+b)>>1;if(table[i][0]<q)a=i;else b=i;}
 const weight=(q-table[a][0])/(table[b][0]-table[a][0]);
 return [1,2].map(k=>table[a][k]+weight*(table[b][k]-table[a][k]));
}
export function inputFor(mode,p,table=null) {
 const q=p.mass_ratio, r=nativeLobes(q,table);
 let shape=0;
 if(mode==='contact')shape=p.fillout_factor;
 else if(mode==='semi_primary')shape=p.radius_secondary/r[1];
 else if(mode==='semi_secondary')shape=p.radius_primary/r[0];
 return {...p,shape,primary_mass:p.primary_mass??REF_M,primary_teff:p.primary_teff??REF_T};
}
export function geom(mode,p,shapeScale=1){
 const q=p.mass_ratio,r1=lobe(1/q),r2=lobe(q);
 if(mode==='detached')return [p.radius_primary,p.radius_secondary];
 if(mode==='contact'){const s=1+.12*p.shape;return [r1*s,r2*s];}
 if(mode==='semi_primary')return [r1,r2*p.shape*shapeScale];
 return [r1*p.shape*shapeScale,r2];
}
export function transform(mode,p,bounds,kind) {
 const x=Object.keys(bounds).flatMap(k=>{
  const [lo,hi]=bounds[k],v=p[k];
  if(k==='omega')return [p.eccentricity*Math.cos(v*Math.PI/180),p.eccentricity*Math.sin(v*Math.PI/180)];
  if(k==='period')return [2*Math.log(v/lo)/Math.log(hi/lo)-1];
  return [2*(v-lo)/(hi-lo)-1];
 });
 if(kind==='geometry'){
  const [a,b]=geom(mode,p);
  const r=a+b,ci=Math.cos(p.inclination*Math.PI/180);
  x.push(.8*Math.min(1.5,ci/r),.8*Math.min(1,Math.abs(a-b)/r));
 }
 return x;
}
export function makeReferenceBase(table) {
 const disc=table?makeDiscModel(table.table,n,table.fixed):null;
 return (mode,p,base)=>{
  if(base==='flat')return phases.map(()=>1);
  if(base==='discs'){
   try{return disc?.(p)?.model??null;}catch{return null;}
  }
  return normalized(phases.map(physicalReferenceFlux(mode,p)));
 };
}

export function physicalReferenceFlux(mode,p) {
  const [r1,r2]=geom(mode,p);
  const theta=p.inclination*Math.PI/180;
  const cir=mode!=='detached'||!p.eccentricity;
  const orbit=cir?null:eccentricOrbit(p.inclination,p.eccentricity,p.omega);
  const surface2=Math.expm1(26160/p.primary_teff)/Math.expm1(26160/(p.primary_teff*p.temperature_ratio));
  const light=r1*r1+surface2*r2*r2;
  // Numerical rings approximate a linear limb-darkening law, not PHOEBE.
  const radii=Array.from({length:16},(_,k)=>Math.sqrt((k+1)/16));
  const weights=radii.map((r,k)=>.56*Math.sqrt(1-(k+.5)/16)+.44);
  const normal=weights.reduce((a,b)=>a+b)/weights.length;
  function blocked(d,r,s){
   if(d>=r+s)return 0;
   if(d+r<=s)return r*r;
   let val=0;
   for(let i=0;i<radii.length;i++) val+=overlap(d,r*radii[i],s)*(weights[i]-(weights[i+1]??0));
   return val/normal;
  }
  return t=>{
   const a=2*Math.PI*t;
   const {sep,primary}=cir
     ? {sep:Math.hypot(Math.sin(a),Math.cos(a)*Math.cos(theta)),primary:Math.cos(a)>=0}
     : orbit(t);
   return 1-(primary?blocked(sep,r1,r2):surface2*blocked(sep,r2,r1))/light;
  };
}

const ds=(a,b)=>a.reduce((s,v,i)=>s+(v-b[i])**2,0);
export function makeObservedRangePredictor(spec,table=null) {
 const base=makeReferenceBase(table);
 const modes=Object.fromEntries(Object.entries(spec.modes).map(([mode,m])=>{
  if(!m.weights_f32le)return [mode,m];
  const bytes=Uint8Array.from(atob(m.weights_f32le),v=>v.charCodeAt(0));
  const view=new DataView(bytes.buffer);
  if(view.byteLength!==m.centers.length*phases.length*4)throw Error('Invalid range-model weights');
  const weights=m.centers.map((_,r)=>Float32Array.from(phases,(_,i)=>view.getFloat32(4*(r*phases.length+i),true)));
  return [mode,{...m,weights}];
 }));
 return raw=>{
  const mode=modeOf(raw), model=modes[mode];
  if(!model?.accepted || raw.irradiation!==false || (mode==='detached'&&raw.distortion) ||
      (mode!=='detached'&&raw.eccentricity!==0))return null;
  const p=inputFor(mode,raw,spec.lobes);
  // Historical contact and detached training used fixed absolute scale.
  if(!mode.startsWith('semi_')&&(p.primary_mass!==REF_M||p.primary_teff!==REF_T))return null;
  for(const [k,[lo,hi]] of Object.entries(model.bounds)) if(!Number.isFinite(p[k])||p[k]<lo||p[k]>hi) return null;
  if(mode==='detached'){
   const s=.93*(1-p.eccentricity);
   if(p.radius_primary>s*lobe(1/p.mass_ratio)||p.radius_secondary>s*lobe(p.mass_ratio))return null;
  }
  const x=transform(mode,p,model.bounds,model.features);
  const d=model.centers.map(c=>ds(x,c));
  if(!d.length||Math.sqrt(Math.min(...d))>model.maxDistance)return null;
  const guess=base(mode,p,model.base);if(!guess)return null;
  const k=d.map(v=>Math.exp(-model.gamma*v));
  const f=guess.map((v,j)=>v+k.reduce((s,w,i)=>s+w*model.weights[i][j],0));
  const curve=normalized(f);
  if(!curve||curve.some(v=>!Number.isFinite(v)||v<=0))return null;
  return {phases,model:curve,surfaceMode:mode==='detached'?'Detached small-radius preview':mode==='contact'?'Contact envelope · extended observed range':'Semi-detached · extended observed range',
   previewConfidence:'caution',exploratory:true,observedRange:true};
 };
}

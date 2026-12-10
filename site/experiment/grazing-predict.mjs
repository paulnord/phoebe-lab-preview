// Empirical, native-calibrated display guide. This is never used for fits.
import {overlap} from './discs.mjs';
import {geometryPhysicalReason} from './preview-confidence.mjs';

const TAU=2*Math.PI, RAD=Math.PI/180;
const wrap=t=>t-Math.floor(t+.5);
const lobe=q=>{const u=Math.cbrt(q);return .49*u*u/(.6*u*u+Math.log1p(u));};
const safeArea=(d,r,s)=>{
  const h=r+s-d;
  if(h<=0)return 0;
  // The lens formula suffers cancellation just before external tangent.
  if(h<1e-5*Math.min(r,s))return 4/3*Math.sqrt(2*r*s/(r+s))*h**1.5/Math.PI;
  return Math.max(0,overlap(d,r,s));
};
export const modeOfGrazing=p=>p.semidetached?'semi_'+p.donor:p.distortion?'roche':'sphere';
function projectedRadii(p){
  return [p.semidetached&&p.donor==='primary'?lobe(1/p.mass_ratio):p.radius_primary,
    p.semidetached&&p.donor==='secondary'?lobe(p.mass_ratio):p.radius_secondary];
}
function geometry(p) {
  const r=projectedRadii(p), c=Math.cos(p.inclination*RAD);
  const contrast=Math.expm1(26160/p.primary_teff)/Math.expm1(26160/(p.primary_teff*p.temperature_ratio));
  const light=r[0]**2+contrast*r[1]**2;
  const q=p.mass_ratio, tide=(q*r[0]**5+contrast*r[1]**5/q)/light;
  return {r,c,light,contrast,tide};
}
export function grazingFeatures(p){
  const r=projectedRadii(p);
  return [Math.log(r[0]/r[1]),3*(r[0]+r[1]),.8*Math.log(p.mass_ratio),
    1.5*Math.log(p.temperature_ratio),.48*Math.log(p.period),
    .6*Math.log(p.primary_teff/6500),.25*Math.log(p.primary_mass/1.2)];
}
export function grazingAt(p,coeff,phases) {
  const {r,c,light,contrast,tide}=geometry(p);
  const sine2=1-c*c;
  const horizon=[],depth=[];
  for(const t of phases){
    const a=TAU*t,ca=Math.cos(a),s=Math.sin(a);
    const j=ca>=0?0:1, q=coeff.scale[j], sep=Math.hypot(s,c*ca);
    horizon.push(1+tide*coeff.horizon.reduce((sum,coef,k)=>{
      const order=k+1;
      return sum+coef*sine2**((order===1?3:order)/2)*Math.cos(order*a);
    },0));
    depth.push(safeArea(sep,r[0]*q,r[1]*q)*coeff.amp[j]*(j===0?1:contrast)/light);
  }
  return {horizon,depth};
}
const basePhases=Array.from({length:129},(_,j)=>j/128-.5);
function median(arr){return [...arr].sort((a,b)=>a-b)[arr.length>>1];}
export function makeGrazingPredictor(spec,{allowExperimental=false}={}){
  if(spec.schema!==1||spec.passband!=='Johnson:V')throw new Error('Unexpected grazing model');
  return p=>{
    if(p.contact||p.irradiation!==false||p.eccentricity!==0||geometryPhysicalReason(p))return null;
    const m=spec.modes[modeOfGrazing(p)];
    if(!m?.anchors?.length||(!m.accepted&&!allowExperimental))return null;
    const r=projectedRadii(p), {c}=geometry(p), overlapFrac=1-c/(r[0]+r[1]);
    const sep=4.2083*Math.cbrt(p.primary_mass*(1+p.mass_ratio)*p.period**2);
    const g=(mass,radius)=>4.438+Math.log10(mass/(radius*sep)**2);
    if(Math.max(g(p.primary_mass,r[0]),g(p.primary_mass*p.mass_ratio,r[1]))>5.06
       ||Math.min(p.primary_teff,p.primary_teff*p.temperature_ratio)<3500)return null;
    if(!Number.isFinite(overlapFrac)||overlapFrac<m.band[0]||overlapFrac>m.band[1])return null;
    const x=grazingFeatures(p);
    if(!x.every(Number.isFinite)||Object.entries(m.bounds).some(([k,[lo,hi]])=>!Number.isFinite(p[k])||p[k]<lo||p[k]>hi))return null;
    const ds=m.anchors.map(a=>Math.hypot(...a.x.map((y,j)=>y-x[j])));
    const d=Math.min(...ds);
    if(d>m.maxDistance)return null;
    const margin=Math.min((overlapFrac-m.band[0])/.012,
      (m.band[1]-overlapFrac)/.012,(m.maxDistance-d)/.055,1);
    const edgeWeight=margin*margin*(3-2*margin);
    // Smooth weights; no nearest-anchor discontinuities under slider motion.
    const weights=ds.map(d=>Math.exp(-d*d/(2*m.bandwidth*m.bandwidth)));
    const sum=weights.reduce((a,b)=>a+b);
    const blend=(key,j)=>m.anchors.reduce((a,v,i)=>a+weights[i]*v[key][j],0)/sum;
    const coeff=Object.fromEntries(['scale','amp','horizon'].map(k=>[k,m.anchors[0][k].map((_,j)=>blend(k,j))]));
    const phases=new Set(basePhases);
    // For circular orbits the first/last contacts can be solved exactly.
    for(let j=0;j<2;j++){
      const R=(r[0]+r[1])*coeff.scale[j];
      const v=(R*R-c*c)/(1-c*c);
      if(!(v>0&&v<1))continue;
      const width=Math.asin(Math.sqrt(v))/TAU,mid=j*.5;
      for(let k=-16;k<=16;k++)phases.add(wrap(mid+(k/16)*width));
    }
    const nodes=[...phases].sort((a,b)=>a-b);
    const uniform=grazingAt(p,coeff,basePhases);
    const norm=median(uniform.horizon.map((h,j)=>h-uniform.depth[j]));
    const {horizon,depth}=grazingAt(p,coeff,nodes);
    const model=horizon.map((v,j)=>(v-depth[j])/norm);
    if(!model.every(v=>Number.isFinite(v)&&v>0))return null;
    return {model,phases:nodes,previewConfidence:'outside',exploratory:true,
      grazingGuide:true,surfaceMode:'grazing eclipse',edgeWeight,coeff};
  };
}

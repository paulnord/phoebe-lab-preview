import {geometryPhysicalReason} from '../preview-confidence.mjs?v=geometry-caution1';
export function coordinates(p){
 const r=p.radius_primary,s=p.radius_secondary,q=p.mass_ratio,m=p.primary_mass,t=p.primary_teff,t2=t*p.temperature_ratio;
 const ci=Math.cos(p.inclination*Math.PI/180),a=4.20828*Math.cbrt(m*(1+q)*p.period**2);
 const g1=4.438+Math.log10(m/(a*r)**2),g2=4.438+Math.log10(m*q/(a*s)**2);
 const heat=t*Math.sqrt(r)*p.hot_efficiency**.25,bright=v=>1/Math.expm1(26160/v);
 const night=(s/r)**2*bright(t2)/bright(t),day=(s/r)**2*bright((t2**4+.52*heat**4)**.25)/bright(t);
 return {r,s,q,ci,night,x:[Math.log1p(day)*2.4,Math.log1p(night)*8,ci*2.4,Math.log(t/85000)*1.3,(g1-5.7)*.85,
  (g2-4.8)*.7,(p.hot_efficiency-.7)*1.1,Math.log(r/.13)*.53,Math.log(s/.24),(1+q)*r**3*12,(1+1/q)*s**3*8,(t2-5200)/3500]};
}
const d2=(a,b)=>a.reduce((v,x,i)=>v+(x-b[i])**2,0);
export {d2 as squaredDistance, coefficients};
export function regime(p){
 const b=Math.cos(p.inclination*Math.PI/180)/(p.radius_primary+p.radius_secondary);
 return b>1.05?'no_eclipse':b>=.93?'onset':b>.55?'partial':'deep';
}
function coefficients(f,x){
 const v=[...f.trend[0]];
 for(let i=0;i<x.length;i++)for(let j=0;j<v.length;j++)v[j]+=f.trend[i+1][j]*x[i];
 for(let i=0;i<f.x.length;i++){
  const w=Math.exp(-.5*d2(f.x[i],x)/f.length**2);
  for(let j=0;j<v.length;j++)v[j]+=w*f.alpha[i][j];
 }
 return v;
}
function lens(d,r,s){
 if(d>=r+s)return 0;if(d<=Math.abs(r-s))return Math.min(r,s)**2;
 const clip=x=>Math.max(-1,Math.min(1,x));
 return Math.max(0,(r*r*Math.acos(clip((d*d+r*r-s*s)/(2*d*r)))+s*s*Math.acos(clip((d*d+s*s-r*r)/(2*d*s)))-
 .5*Math.sqrt(Math.max(0,(r+s-d)*(r+s+d)*(d+r-s)*(d+s-r))))/Math.PI);
}
const supported=(spec,d,p,hashes)=>{
 if(!d||d.model_disabled||d.native_passband!=='Johnson:V'||!spec.stars.includes(d.atlas_id)||!spec.models[p.hot_atmosphere]||
    (d.atlas_id==='hen211'&&p.hot_atmosphere!=='blackbody')||p.contact||p.semidetached||p.eccentricity!==0||
    !p.distortion||!p.irradiation||(p.hot_atmosphere==='tmap_sdO'&&Math.abs(p.hot_loghefrac+.97)>1e-8)||geometryPhysicalReason(p))return false;
 if(!Object.entries(spec.tables).every(([k,v])=>hashes?.[k]===v))return false;
 return withinLimits(spec,p);
};
export function withinLimits(spec,p){
 return Object.entries(spec.limits).every(([k,[a,b]])=>{
   const v=k==='secondary_teff'?p.primary_teff*p.temperature_ratio:p[k];return Number.isFinite(v)&&v>=a-1e-10&&v<=b+1e-10;
 });
}
function tier(spec,star,p,x){
 const cell=spec.calibration?.[star+'/'+p.hot_atmosphere+'/'+regime(p)]??[];
 const near=cell.map(c=>[d2(x,c.x),c]).sort((a,b)=>a[0]-b[0]);
 const radiusCells=new Set(),matches=[];
 for(const [d,c] of near){
  if(d>spec.calibrationRadius**2)break;
  if(radiusCells.has(c.cell))continue;radiusCells.add(c.cell);matches.push(c);if(matches.length===5)break;
 }
 if(matches.length<5||!matches.every(c=>c.good))return 'outside';
 return matches.every(c=>c.strict)?'good':'caution';
}
export function wideHot(spec,d,p,hashes,grid){
 if(!supported(spec,d,p,hashes))return null;
 const co=coordinates(p),curve=physicalHotCurve(spec,p,co,grid);
 if(curve)curve.previewConfidence=tier(spec,d.atlas_id,p,co.x);
 return curve;
}
export function physicalHotCurve(spec,p,co,grid,jointFit=false){
 const {r,s,q,ci,night,x}=co,[c,one,two]=spec.models[p.hot_atmosphere].map(f=>coefficients(f,x));
 const sr=r*(1-(1+4*q)*r**3/6),ss=s*(1-(1+4/q)*s**3/6);
 const a1=Math.max(.005,c.reduce((v,z)=>v+z,0)/(1+night));
 const a2=Math.max(.005,c.reduce((v,z,i)=>v+(i%2?-z:z),0)-a1);
 const phases=grid??Array.from({length:257},(_,i)=>-.5+i/256);
 const depths=jointFit ? [0,0] : null;
 const y=phases.map(ph=>{
  const a=2*Math.PI*ph,side=Math.cos(a),d=Math.hypot(Math.sin(a),ci*side);
  const [R,S,v,amp]=side>=0?[sr,ss,one,a1]:[ss,sr,two,a2];
  const b=lens(d,R,S)/R**2,g=lens(d,.75*R,S)/(.75*R)**2,h=lens(d,1.018*R,1.018*S)/(1.018*R)**2;
  const continuum=c.reduce((v,z,k)=>v+z*Math.cos(k*a),0);
  const loss=amp*(v[0]*b+v[1]*(g-b)+v[2]*(h-b));
  if(depths && (ph===0 || ph===-.5))depths[ph===0?0:1]=Math.max(0,loss);
  return continuum-loss;
 });
 if(y.some(v=>!Number.isFinite(v)||(!jointFit&&v<=0)))return null;
 const sorted=y.slice(0,-1).sort((a,b)=>a-b),n=sorted.length;
 const norm=(sorted[Math.floor((n-1)/2)]+sorted[Math.floor(n/2)])/2;
 if(norm<=0)return null;
 const flux=y.map(v=>v/norm);
 // Stable softplus on normalized flux, matching the joint phase-residual training.
 const positive=v=>Math.max(v,0)+.01*Math.log1p(Math.exp(-Math.abs(v)/.01));
 const curve={phases,model:jointFit?flux.map(positive):flux,hotWide:true};
 if(depths)curve.estimatedDepths=depths.map(value=>value/norm);
 return curve;
}

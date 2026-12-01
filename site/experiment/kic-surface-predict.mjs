// PHOEBE 2.5.4 Johnson V local surrogate. Timing only folds the observations;
// the orbital phase curve is independent of the timestamp of phase zero.
import {geometryPhysicalReason} from './preview-confidence.mjs';
import {eccentricAnomalyAtPhase} from './eccentric-orbit.mjs';
import {makeReferenceBase} from './observed-range-predict.mjs';

const widePhases=Array.from({length:129},(_,j)=>j/128-.5);
const discs=makeReferenceBase();
const radians=Math.PI/180;
const lambert=c=>(Math.sqrt(Math.max(0,1-c*c))+(Math.PI-Math.acos(c))*c)/Math.PI;
const normalize=values=>{
  if(values.some(v=>!Number.isFinite(v)||v<=0))return null;
  const norm=values.slice().sort((a,b)=>a-b)[values.length>>1];
  return values.map(v=>v/norm);
};

// A wide teaching sketch: actual requested geometry and limb-darkened discs,
// with leading quadrupole tides and Lambert heating. Not a Roche-mesh solver.
// At fixed fractional radii the sketch ignores absolute-gravity/atmosphere
// changes from primary mass and period; the native solver retains them.
function wideSketch(p) {
  const spherical=discs('detached',p,'geometric');
  if(!spherical)return null;
  const e=p.eccentricity,q=p.mass_ratio,r=p.radius_primary,s=p.radius_secondary;
  const w=p.omega*radians,i=p.inclination*radians;
  const sw=Math.sin(w),cw=Math.cos(w),si=Math.sin(i);
  const anomaly=eccentricAnomalyAtPhase(e,p.omega);
  const brightness=Math.expm1(26160/p.primary_teff)/Math.expm1(26160/(p.primary_teff*p.temperature_ratio));
  const l1=r*r/(r*r+brightness*s*s),l2=1-l1;
  const aTide=p.distortion?1.4*(l1*q*r**3+l2*s**3/q):0;
  const h1=p.irradiation?.25*l2*r*r:0, h2=p.irradiation?.25*l1*s*s:0;
  return normalize(widePhases.map((phase,j)=>{
    const E=anomaly(phase), d=1-e*Math.cos(E);
    const across=((Math.cos(E)-e)*sw+Math.sqrt(1-e*e)*Math.sin(E)*cw)/d;
    const c=Math.max(-1,Math.min(1,across*si));
    const tides=aTide*(1-2*c*c)/d**3;
    const heating=(h1*lambert(c)+h2*lambert(-c))/d**2;
    return spherical[j]*(1+tides+heating);
  }));
}


const wrap=x=>x-Math.floor(x+.5);
function secondaryPhase({eccentricity:e,omega}) {
  const w=omega*Math.PI/180;
  const mean=v=>{
    const E=2*Math.atan2(Math.sqrt(1-e)*Math.sin(v/2),Math.sqrt(1+e)*Math.cos(v/2));
    return E-e*Math.sin(E);
  };
  return wrap((mean(1.5*Math.PI-w)-mean(.5*Math.PI-w))/(2*Math.PI));
}

export function makeKicSurfacePredictor(spec) {
  const {center,steps,phases,curves,secondaryPhases,maxL1}=spec;
  const n=phases.length-1;
  const sample=(curve,phi)=>{
    const index=(wrap(phi)+.5)*n, a=Math.min(n-1,Math.floor(index));
    return curve[a]+(curve[a+1]-curve[a])*(index-a);
  };
  const axes=Object.keys(center);
  function local(p,x) {
    // Put the native samples' secondary eclipses at the target conjunction
    // before interpolating; otherwise changing e and ω smears the eclipse.
    const sec=secondaryPhase(p);
    const model=phases.map(phi=>{
      const weight=Math.max(0,Math.min(1,(.20-Math.abs(wrap(phi-sec)))/.125));
      const aligned=k=>sample(curves[k],phi+weight*(secondaryPhases[k]-sec));
      const base=aligned(0);
      return x.reduce((y,v,k)=>v===0?y:y+Math.abs(v)*(aligned(1+k+(v>0?x.length:0))-base),base);
    });
    return normalize(model);
  }
  return (p,allowExploratory=false)=>{
    if(p.contact || p.semidetached || !(p.distortion || p.irradiation) || geometryPhysicalReason(p))return null;
    const x=axes.map(key=>(p[key]-center[key])/steps[key]);
    if(x.some(v=>!Number.isFinite(v)) || p.radius_primary<=0 || p.radius_secondary<=0 ||
       p.eccentricity<0 || p.eccentricity>=1 || p.primary_teff<=0 || p.temperature_ratio<=0 ||
       p.primary_mass<=0 || p.period<=0 || p.inclination<0 || p.inclination>90)return null;
    const motion=x.reduce((sum,v)=>sum+Math.abs(v),0);
    const stretch=Math.max(motion/maxL1,...x.map(Math.abs));
    const both=p.distortion===true && p.irradiation===true;
    const surfaceMode=both?'tides and heating':p.distortion?'tides':'heating';
    const meta={surfaceMode,surfaceRegion:'KIC 4544587 neighborhood',observedRange:true};
    if(both && stretch<=1+1e-9){
      const model=local(p,x);
      if(model)return {...meta,phases,model,previewConfidence:motion<=.72?'good':'caution'};
    }
    if(!allowExploratory)return null;
    const wide=wideSketch(p);
    if(!wide)return null;
    if(both && stretch>1 && stretch<1.5){
      // Blend toward the sketch across the boundary. The learned model
      // itself never evaluates coordinates beyond its local domain.
      const anchor=Object.fromEntries(axes.map((k,j)=>[k,center[k]+x[j]/stretch*steps[k]]));
      const near=local(anchor,x.map(v=>v/stretch));
      if(near){
        const weight=(1.5-stretch)/.5;
        const blend=normalize(phases.map((_,j)=>{
          const a=j>>1;
          const v=(j%2)?(wide[a]+wide[a+1])/2:wide[a];
          return weight*near[j]+(1-weight)*v;
        }));
        if(blend)return {...meta,phases,model:blend,previewConfidence:'outside',kicSketch:true};
      }
    }
    return {...meta,phases:widePhases,model:wide,previewConfidence:'outside',kicSketch:true};
  };
}

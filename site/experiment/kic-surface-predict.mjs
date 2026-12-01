// PHOEBE 2.5.4 Johnson V local surrogate. Timing only folds the observations;
// the orbital phase curve is independent of the timestamp of phase zero.
import {geometryPhysicalReason} from './preview-confidence.mjs';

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
  return p=>{
    if(p.contact || p.semidetached || p.distortion!==true || p.irradiation!==true ||
       geometryPhysicalReason(p)) return null;
    const x=axes.map(key=>(p[key]-center[key])/steps[key]);
    const motion=x.reduce((sum,v)=>sum+Math.abs(v),0);
    // Do not extrapolate outside the single-axis bounds or the tested
    // neighborhood for simultaneous changes.
    if(x.some(v=>!Number.isFinite(v)||Math.abs(v)>1+1e-9)||motion>maxL1+1e-9)return null;
    // Put the native samples' secondary eclipses at the target conjunction
    // before interpolating; otherwise changing e and ω smears the eclipse.
    const sec=secondaryPhase(p);
    const model=phases.map(phi=>{
      const weight=Math.max(0,Math.min(1,(.20-Math.abs(wrap(phi-sec)))/.125));
      const aligned=k=>sample(curves[k],phi+weight*(secondaryPhases[k]-sec));
      const base=aligned(0);
      return x.reduce((y,v,k)=>v===0?y:y+Math.abs(v)*(aligned(1+k+(v>0?x.length:0))-base),base);
    });
    if(model.some(v=>!Number.isFinite(v)||v<=0))return null;
    const norm=model.slice().sort((a,b)=>a-b)[(model.length-1)/2];
    return {phases,model:model.map(v=>v/norm),surfaceMode:'tides and heating',
            surfaceRegion:'KIC 4544587 neighborhood',previewConfidence:motion<=.72?'good':'caution',
            observedRange:true};
  };
}

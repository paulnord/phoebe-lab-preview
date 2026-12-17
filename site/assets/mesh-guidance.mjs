// Sky geometry in semimajor-axis units. A near miss may develop a small
// eclipse before the next slider event. Never wait for a dip in sampled flux.
export const nativeTargets = [1000, 1500, 4000, 8000, 16000];

export function nativeTarget(p, quality, override) {
  if (override != null) return override;
  if (quality === 'refined') return 1500;
  if (['blackbody','tmap_sdO'].includes(p.hot_atmosphere)) return 600;
  return p.contact || p.semidetached ? 800 : 400;
}

const rad = Math.PI/180;
function mean(nu,e) {
  const E = 2*Math.atan2(Math.sqrt(1-e)*Math.sin(nu/2), Math.sqrt(1+e)*Math.cos(nu/2));
  return E - e*Math.sin(E);
}

// Minimize projected separation on the appropriate side of an eccentric
// orbit. This is the same eight-step solve used when fitting the correction.
export function conjunction(p, secondary) {
  const e=p.eccentricity, w=rad*p.omega, ci=Math.cos(rad*p.inclination);
  const radius=p.radius_primary+p.radius_secondary;
  let t=(secondary?1.5:.5)*Math.PI;
  const k=1-ci*ci;
  for(let j=0;j<8;j++) {
    const s=Math.sin(t), c=Math.cos(t), a=1-k*s*s;
    if(a<1e-13) break;
    const u=e*Math.cos(t-w), v=e*Math.sin(t-w), h=k*s*c;
    const f=v/(1+u)-h/a;
    const jac=(u+e*e)/(1+u)**2-k*Math.cos(2*t)/a-2*(h/a)**2;
    if(Math.abs(jac)<1e-12) break;
    t-=Math.max(-.08,Math.min(.08,f/jac));
  }
  const d=(1-e*e)/(1+e*Math.cos(t-w));
  const impact=d*Math.hypot(Math.cos(t),ci*Math.sin(t))/radius;
  const center=((mean(t-w,e)-mean(Math.PI/2-w,e))/(2*Math.PI)+1.5)%1-.5;
  const width=radius*Math.sqrt(Math.max(0,1-impact**2))*d/(Math.PI*Math.sqrt(1-e*e));
  return {center,impact,width,secondary};
}

export function meshAdvice(p, mesh, phases) {
  // The detached spherical approximation is unreliable for shared envelopes.
  if(p.contact || p.semidetached || p.inclination<40) return null;
  const candidates=[conjunction(p,false),conjunction(p,true)].filter(g=>
    Number.isFinite(g.impact) && (g.impact>=.95 && g.impact<=1.045 ||
      g.impact<1 && g.width*512<5));
  if(!candidates.length) return null;
  const finer=mesh<8000, denser=phases<513;
  if(!finer && !denser) return null;
  const grazing=candidates.some(g=>g.impact>=.95);
  const title=grazing?'Possible grazing eclipse':'Narrow eclipse';
  const effect=finer && denser ? 'A coarse surface can mask a small dip, and sparse phases can skip its minimum.' :
    finer ? 'A coarse surface can mask a small dip or create a false trough.' :
    'A finer surface still needs enough phase samples to resolve the dip.';
  const action=finer?'Use 8,000 triangles'+(denser?' and 513 phases':''):'Use 513 phases';
  return {title,effect,action,finer,denser};
}

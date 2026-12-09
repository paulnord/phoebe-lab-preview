// Interpolate only the radius of the free component. Each interval has an
// independent native check, and each curve uses the Lab's Johnson V band.
import {freeLobeRadius} from './preview-confidence.mjs?v=semi-radius1';

// Region sampled by the independent wider-radius benchmark for the general
// ordinary-binary model. Its existing nearest-training-example guard still applies.
export function wideOrdinaryRadius(p){
  if(!p.semidetached || p.contact || p.eccentricity!==0)return false;
  const primaryFree=p.donor==='secondary', q=p.mass_ratio;
  const radius=primaryFree?p.radius_primary:p.radius_secondary;
  return q >= (primaryFree ? .18 : .55) && q <= (primaryFree ? 1.4 : 1.5) &&
    radius > (primaryFree ? .32 : .29) && radius <= Math.min(.5,.985*freeLobeRadius(q,p.donor)) &&
    p.inclination>=68 && p.inclination<=90 && p.temperature_ratio>=.60 && p.temperature_ratio<=1 &&
    p.primary_teff>=5500 && p.primary_teff<=8500 && p.primary_mass>=.9 && p.primary_mass<=1.6 &&
    p.period>=.6 && p.period<=2.4;
}

export function sessionRadiusCalibration(spec){
  if(spec?.native!=='2.5.4' || spec.passband!=='Johnson:V' || spec.phases!==257 ||
     !Array.isArray(spec.tracks) || !spec.tracks.length || spec.tracks.length>24 ||
     !(spec.rmsLimit>0 && spec.rmsLimit<=.005 && spec.peakLimit>0 && spec.peakLimit<=.02))return null;
  const keys=['inclination','temperature_ratio','mass_ratio','period','primary_mass','primary_teff'];
  const valid=spec.tracks.every(t=>t?.fixed && keys.every(k=>Number.isFinite(t.fixed[k])) &&
    ['primary','secondary'].includes(t.fixed.donor) && typeof t.fixed.irradiation==='boolean' &&
    Array.isArray(t.radii) && t.radii.length>=2 && t.radii.length<=128 &&
    t.radii.every((r,i)=>Number.isFinite(r) && r>=.015 && r<=.5 && (!i||r>t.radii[i-1])) &&
    Array.isArray(t.curves) && t.curves.length===t.radii.length &&
    t.curves.every(c=>Array.isArray(c)&&c.length===spec.phases&&c.every(v=>Number.isFinite(v)&&v>0)) &&
    Array.isArray(t.errors) && t.errors.length===t.radii.length-1 &&
    t.errors.every(e=>Array.isArray(e)&&e.length===2&&e.every(v=>Number.isFinite(v)&&v>=0)));
  return valid?spec:null;
}

export function makeSemiRadiusPredictor(spec){
  const phases=Array.from({length:spec.phases},(_,i)=>i/(spec.phases-1)-.5);
  return (p,passband='Johnson:V')=>{
    if(!p.semidetached || p.contact || p.eccentricity!==0 || passband!==spec.passband) return null;
    const track=spec.tracks.find(t=>Object.entries(t.fixed).every(([key,v])=>
      typeof v==='number' ? Math.abs(p[key]-v)<=1e-10*Math.max(1,Math.abs(v)) : p[key]===v));
    if(!track)return null;
    const r=p[p.donor==='secondary'?'radius_primary':'radius_secondary'];
    const {radii,curves,errors}=track;
    if(!Number.isFinite(r)||r<radii[0]||r>radii.at(-1))return null;
    const b=radii.findIndex(v=>v>=r);
    let model=curves[b];
    if(r!==radii[b]){
      const a=b-1,[rms,peak]=errors[a];
      if(rms>spec.rmsLimit || peak>spec.peakLimit)return null;
      const w=(r-radii[a])/(radii[b]-radii[a]);
      model=curves[a].map((v,i)=>v+w*(curves[b][i]-v));
    }
    return {phases,model,semiRadius:true,previewConfidence:'caution',surfaceMode:'native radius interpolation',omitted:[]};
  };
}

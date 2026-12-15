// The loaded file's defaults and the editable model are separate values.
export const modelMode=p=>p.contact?'contact':p.semidetached?'semi':'detached';

export function geometryDefaults(defaults,mode,donor='primary') {
  if(mode==='contact')return {...defaults,contact:true};
  if(mode==='semi')return {...defaults,semidetached:true,donor,
    radius_secondary:donor==='primary'?.195:defaults.radius_secondary,
    radius_primary:donor==='secondary'?.222:defaults.radius_primary};
  return {...defaults};
}

const timing=['period','epoch'];

export function fileDefaults(defaults,dataset,mode,donor,preset) {
  const result=preset?{...defaults,...preset}:geometryDefaults(defaults,mode,donor);
  for(const key of timing){
    const value=preset?.[key]??dataset[key];
    if(Number.isFinite(value)&&(key!=='period'||value>0)) result[key]=value;
  }
  return result;
}

export function switchModelGeometry(current,mode,snapshots,defaults) {
  const prior=modelMode(current);
  if(mode===prior)return current;
  snapshots[prior]={...current};
  let next=snapshots[mode];
  if(!next){
    const fresh=geometryDefaults(defaults,mode);
    // Preserve physical values meaningful in both models, but initialize
    // topology-specific geometry independently of the previous mode.
    next={...fresh,inclination:current.inclination,mass_ratio:current.mass_ratio,
      temperature_ratio:current.temperature_ratio,
      primary_mass:current.primary_mass??defaults.primary_mass,primary_teff:current.primary_teff??defaults.primary_teff};
  }
  const result={...next,period:current.period,epoch:current.epoch};
  if(current.model_passband)result.model_passband=current.model_passband;
  else delete result.model_passband;
  return result;
}

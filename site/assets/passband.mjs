export const BAND_LABELS=Object.freeze({'Johnson:V':'Johnson V','OGLE-IV:I':'OGLE I','GaiaDR3:G':'Gaia DR3 G',
  'Kepler:mean':'Kepler / K2','TESS:T':'TESS'});
export const MODEL_BANDS=Object.freeze(['Johnson:V','OGLE-IV:I','GaiaDR3:G']);
export const bandLabel=band=>BAND_LABELS[band]??band;
export function observedBand(d){
  if(!d)return null;
  if(Object.hasOwn(d,'observed_passband'))return d.observed_passband;
  if(d.live_blackbody_passband)return d.live_blackbody_passband;
  if(d.model_passband_proxy)return d.band??null;
  if(d.catalog_id==='TIC 50938640'||/\bTESS\b/.test(d.name??''))return 'TESS:T';
  if(/\bKepler\b|\bK2\b/.test(d.name??''))return 'Kepler:mean';
  if(d.native_passband || d.synthetic)return d.native_passband??'Johnson:V';
  return d.band??null;
}
export const modelBand=(dataset,p)=>p?.model_passband??dataset?.live_blackbody_passband??'Johnson:V';
export const pairedBandPreset=d=>MODEL_BANDS.slice(1).includes(d?.live_blackbody_passband??d?.observed_passband);
export const bandSupported=(band,p,native,d)=>band==='Johnson:V' ||
  (MODEL_BANDS.includes(band)&&native&&pairedBandPreset(d)&&p?.hot_atmosphere==='blackbody'&&!p.contact&&!p.semidetached);
export const bandMismatch=(d,p)=>!!observedBand(d)&&observedBand(d)!==modelBand(d,p);

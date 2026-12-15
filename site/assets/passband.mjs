export const BAND_LABELS=Object.freeze({
  'Johnson:V':'Johnson V', 'Johnson:U':'Johnson U', 'Johnson:B':'Johnson B',
  'SDSS:g':'SDSS g', 'SDSS:r':'SDSS r', 'Cousins:I':'Cousins I', 'GaiaDR3:BP':'Gaia DR3 BP',
  'GaiaDR3:RP':'Gaia DR3 RP', 'TESS:T':'TESS', 'Johnson:J':'Johnson J',
  'OGLE-IV:I':'OGLE I', 'GaiaDR3:G':'Gaia DR3 G', 'Kepler:mean':'Kepler / K2'
});
export const CLASSIC_BANDS=Object.freeze(['Johnson:V','Johnson:U','Johnson:B','SDSS:g','SDSS:r',
  'Cousins:I','GaiaDR3:BP','GaiaDR3:RP','TESS:T','Johnson:J']);
const pairedBands=['OGLE-IV:I','GaiaDR3:G'];
export const MODEL_BANDS=Object.freeze([...CLASSIC_BANDS,...pairedBands]);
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
export const pairedBandPreset=d=>pairedBands.includes(d?.live_blackbody_passband??d?.observed_passband);
export const bandSupported=(band,p,native,d)=>band==='Johnson:V' ||
  (native && (CLASSIC_BANDS.includes(band) ||
    (pairedBands.includes(band)&&pairedBandPreset(d)&&p?.hot_atmosphere==='blackbody'&&!p.contact&&!p.semidetached)));
export const bandMismatch=(d,p)=>!!observedBand(d)&&observedBand(d)!==modelBand(d,p);

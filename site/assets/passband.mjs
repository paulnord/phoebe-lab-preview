export const BAND_LABELS=Object.freeze({
  'INTWFC:g':'INT/WFC g', 'INTWFC:r':'INT/WFC r', 'INTWFC:i':'INT/WFC i',
  '2MASS:J':'2MASS J', '2MASS:H':'2MASS H', '2MASS:Ks':'2MASS Ks',
  'Johnson:V':'Johnson V', 'Johnson:U':'Johnson U', 'Johnson:B':'Johnson B',
  'Cousins:R':'Cousins R', 'SDSS:u':'SDSS u', 'SDSS:i':'SDSS i', 'SDSS:z':'SDSS z',
  'SDSS:g':'SDSS g', 'SDSS:r':'SDSS r', 'Cousins:I':'Cousins I', 'GaiaDR3:BP':'Gaia DR3 BP',
  'GaiaDR3:RP':'Gaia DR3 RP', 'TESS:T':'TESS', 'Johnson:J':'Johnson J',
  'OGLE-IV:I':'OGLE-IV I', 'GaiaDR3:G':'Gaia DR3 G', 'Kepler:mean':'Kepler / K2'
});
export const CLASSIC_BANDS=Object.freeze(['Johnson:V','Johnson:U','Johnson:B','SDSS:g','SDSS:r',
  'Cousins:I','GaiaDR3:BP','GaiaDR3:RP','TESS:T','Johnson:J','OGLE-IV:I','GaiaDR3:G','Kepler:mean',
  'Cousins:R','SDSS:u','SDSS:i','SDSS:z',
  '2MASS:J','2MASS:H','2MASS:Ks','INTWFC:i']);
// Keep the native selectors grouped by filter family, independent of the trained preview order.
export const MODEL_BANDS=Object.freeze(['Johnson:V','Johnson:U','Johnson:B','Johnson:J',
  'Cousins:R','Cousins:I','SDSS:u','SDSS:g','SDSS:r','SDSS:i','SDSS:z',
  'GaiaDR3:BP','GaiaDR3:G','GaiaDR3:RP','TESS:T','OGLE-IV:I','Kepler:mean',
  '2MASS:J','2MASS:H','2MASS:Ks','INTWFC:i']);
export const OU5_BANDS=Object.freeze(['INTWFC:g','INTWFC:r','INTWFC:i']);
export const ou5Band=d=>d?.atlas_id==='ou5' && OU5_BANDS.includes(d.observed_passband)
  && d.observed_passband===d.native_passband ? d.observed_passband : null;
export const bandLabel=band=>BAND_LABELS[band]??band;
const bandCollator=new Intl.Collator('en',{sensitivity:'base',numeric:true});
export const compareBandLabels=(a,b)=>bandCollator.compare(bandLabel(a),bandLabel(b));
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
const k2Trial=d=>d?.atlas_id==='th315' && d.observed_passband==='K2 broad band' &&
  d.comparison_passband==='Kepler:mean';
export const pairedBandPreset=d=>k2Trial(d) || (d?.live_blackbody_passband===d?.native_passband &&
  ((d?.atlas_id==='th315' && d.native_passband==='OGLE-IV:I') ||
   (d?.atlas_id==='phr1040' && d.native_passband==='GaiaDR3:G')));
export const bandSupported=(band,p,native,d)=>band==='Johnson:V' || (native && (MODEL_BANDS.includes(band) || (!!ou5Band(d) && OU5_BANDS.includes(band))));
export const bandMismatch=(d,p)=>!!observedBand(d)&&observedBand(d)!==modelBand(d,p);
export const observedLabel=d=>d?.atlas_id==='th315' && d.model_disabled && /K2/.test(d.name)
  ? 'K2' : d?.observed_passband==='Kepler:mean' && d?.integration_seconds && /KIC 4544587/.test(d.name)
  ? 'Kepler' : bandLabel(observedBand(d));

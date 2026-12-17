import {bandLabel} from './passband.mjs';

// Editable trial values, not reproduced solutions or fit results. The loaded
// observations keep their own timing, passband, and source metadata.
const nearContact={semidetached:true, donor:'secondary', inclination:87, primary_mass:2,
  primary_teff:9340, temperature_ratio:5240/9340, mass_ratio:.422, radius_primary:.335};
const abCas={semidetached:true, donor:'secondary', inclination:89, primary_mass:2.01,
  primary_teff:8080, temperature_ratio:4925/8080, mass_ratio:.184, radius_primary:.267};
// AS Eri's published q≈0.105 is below this Lab's native limit. Use a clearly
// labeled in-range starting value rather than silently changing that limit.
const asEri={semidetached:true, donor:'secondary', inclination:81, primary_mass:1.9,
  primary_teff:8450, temperature_ratio:.56, mass_ratio:.14, radius_primary:.161};
const coolDetached={inclination:87.5, primary_mass:.66, primary_teff:3800,
  temperature_ratio:.95, mass_ratio:.62/.66, radius_primary:.074, radius_secondary:.071};
const coolContact={contact:true, inclination:56, primary_mass:.54,
  primary_teff:4200, temperature_ratio:.92, mass_ratio:.34/.54, fillout_factor:.30};
const compact={inclination:85, primary_mass:.5945, primary_teff:110000, temperature_ratio:4150/110000,
  mass_ratio:.60, radius_primary:.06767, radius_secondary:.24060, distortion:true,
  irradiation:true, hot_atmosphere:'blackbody', hot_efficiency:.60, companion_atmosphere:'ck2004'};

const presets=[
  [/^examples\/observed-kw-per-johnson-[ubv]\.json$/, nearContact, 'Near-contact trial · secondary fills its Roche lobe'],
  [/^examples\/observed-abcas-tess-s18\.json$/, abCas, 'Semi-detached trial · stellar pulsations not modeled'],
  [/^examples\/observed-as-eri-tess-s4\.json$/, asEri, 'Semi-detached trial · q starts at the Lab limit (0.14); pulsations not modeled'],
  [/^examples\/observed-j0154-(2mass-[jhk]|sdss-[griz])\.json$/, coolDetached, 'Detached M-dwarf trial'],
  [/^examples\/observed-j0016-sdss-[ugriz]\.json$/, coolContact, 'Contact-binary trial'],
  [/^examples\/observed-phr1040-gaia-(bp|rp)\.json$/, compact, 'Hot-primary trial · phase zero is illustrative'],
];
const aliases={'2MASS J':'2MASS:J','2MASS H':'2MASS:H','2MASS Ks':'2MASS:Ks'};
export const hasObservedStarter=key=>presets.some(([pattern])=>pattern.test(key));

// The observations retain their actual instrument labels. These defaults
// select comparison curves and never grant a matched instrumental response.
const atlasTrials=new Map([
  ['hot-atlas-abell63-I','Cousins:I'],
  ['hot-atlas-g2837-B','Johnson:B'],
  ['hot-atlas-g2837-R','Cousins:R'],
  ['hot-atlas-g2837-i','SDSS:i'],
  ['hot-atlas-hen211-i','SDSS:i'],
  ['hot-atlas-hen2155-Hbc','SDSS:g'],
  ['hot-atlas-ou5-g','SDSS:g'],
  ['hot-atlas-ou5-r','SDSS:r'],
  ['hot-atlas-ou5-i','SDSS:i'],
  ['observed-th315-k2-11a','Kepler:mean'],
  ['observed-th315-k2-11b','Kepler:mean'],
].map(([slug,band])=>['examples/'+slug+'.json',band]));
export const atlasTrialBand=key=>atlasTrials.get(key);

function atlasTrial(data,band){
  let p=data.starting_parameters;
  let note='Editable trial model · '+bandLabel(band)+' approximation for shape comparison';
  const additions={};
  if(data.atlas_id==='th315'){
    // Use the same binary as the Th 3-15 OGLE trial with K2's own ephemeris.
    p={inclination:68,primary_mass:.6002707189685936,mass_ratio:1,primary_teff:55000,
      temperature_ratio:26000/55000,radius_primary:.3630623520126283,radius_secondary:.3157063930544594,
      eccentricity:0,omega:90,distortion:true,irradiation:false,hot_atmosphere:'blackbody',
      hot_efficiency:1,companion_atmosphere:'blackbody'};
    additions.integration_seconds=1764;
    note+=' · OGLE stellar parameters · 29.4-minute average · aperture dilution unmodeled';
  }else if(data.atlas_id==='abell63' || data.atlas_id==='hen211'){
    additions.archived_starting_parameters=p;
    p={...p,hot_atmosphere:'blackbody'};
    note+=' · blackbody primary because the preset exceeds TMAP coverage';
  }else if(data.atlas_id==='hen2155'){
    // The published secondary overflows its detached lobe in this geometry.
    p={...data.published_starting_parameters,radius_secondary:.22,temperature_ratio:4000/90000};
    note+=' · broad band over narrow Hβ continuum · trial R₂/a = 0.22 and T₂ = 4,000 K for a detached CK2004 companion';
  }else if(data.atlas_id==='ou5'){
    note+=' · mixed instruments with no individual exposure correction';
  }
  return {...data,...additions,observed_passband:data.band,comparison_passband:band,
    model_disabled:false,native_preview_blocked:false,description:data.band+' · '+note,
    starting_parameters:{...p,period:data.period,epoch:data.epoch,model_passband:band},
    provenance:{...data.provenance,model_note:note}};
}

export function withObservedStarter(key,data,native){
  if(native && atlasTrials.has(key))return atlasTrial(data,atlasTrials.get(key));
  const record=presets.find(([pattern])=>pattern.test(key));
  if(!record)return data;
  const band=aliases[data.observed_passband]??data.observed_passband;
  // The browser model supports V only. Don't silently substitute V on an
  // observed non-V row or lift the exclusions on unrelated atlas entries.
  if(!native && band!=='Johnson:V')return data;
  const [,p,note]=record;
  const source=(data.description??'').replace(/\s*·\s*observations only\s*$/i,'');
  return {...data,model_disabled:false,observed_passband:band,
    description:source+' · Editable trial model, not a published fit',
    starting_parameters:{...p,model_passband:band},
    provenance:{...data.provenance,model_note:note+'; editable starting values, not a reproduced fit.'}};
}

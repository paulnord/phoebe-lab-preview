import assert from 'node:assert/strict';
import {contactTemperaturePreview as preview} from '../site/experiment/contact-temperature-preview.mjs';
const p={contact:true,semidetached:false,eccentricity:0,irradiation:false,inclination:71.44,
  primary_mass:1.2,primary_teff:6213,temperature_ratio:.64,mass_ratio:.75,fillout_factor:.25,period:1.1113636};
const approx={previewConfidence:'caution',phases:[-.5,0,.5],model:[.9,.8,.9]};
const show=ref=>{
  assert.equal(ref.primary_teff,6300);
  assert.ok(Math.abs(ref.temperature_ratio-.637)<.002);
  for(const k of ['inclination','mass_ratio','fillout_factor','period'])assert.equal(ref[k],p[k]);
  return approx;
};
assert.equal(preview(p,show).previewConfidence,'outside');
assert.equal(preview(p,show).contactTemperatureSketch,true);
for(const change of [{contact:false},{irradiation:true},{eccentricity:.1},{fillout_factor:1},{primary_teff:3000},{primary_teff:6300}])
  assert.equal(preview({...p,...change},()=>{throw Error('unsupported request');}),null);
assert.equal(preview(p,()=>({...approx,boundaryHeld:true})),null);
assert.equal(preview(p,()=>({...approx,model:[1,NaN,1]})),null);
console.log('Contact contrast remap and invalid/extrapolation guard passed.');

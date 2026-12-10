import assert from 'node:assert/strict';
import fs from 'node:fs';
import {makeCabbageRangePredictor} from '../site/experiment/cabbage-range-predict.mjs';
const spec=JSON.parse(fs.readFileSync(new URL('../site/experiment/primary-donor-neighborhood.json',import.meta.url)));
const predict=makeCabbageRangePredictor(spec);
const p={inclination:89.8,radius_secondary:.229,temperature_ratio:.82,mass_ratio:.24,
  period:1.1113642,primary_mass:.93,primary_teff:6213,epoch:54954.1862,omega:90,eccentricity:0,
  semidetached:true,contact:false,donor:'primary',irradiation:false,distortion:false};
const anchor=predict(p);
assert.equal(anchor?.surfaceMode,'semi-detached · primary-donor neighborhood');
assert.equal(anchor.previewConfidence,'outside');
assert.equal(anchor.model.length,129);
assert.ok(anchor.model.every(x=>Number.isFinite(x)&&x>0));
const moved=predict({...p,inclination:87.8});
assert.ok(moved);
assert.notDeepEqual(moved.model,anchor.model);
assert.deepEqual(predict({...p,epoch:1,radius_primary:.18})?.model,anchor.model);
for(const patch of [{irradiation:true},{donor:'secondary'},{eccentricity:.01},
  {radius_secondary:.29},{primary_mass:2},{contact:true}])assert.equal(predict({...p,...patch}),null);
console.log('PASS KIC 9164694 primary-donor preview, slider response, and support guards');

const warm={...p,inclination:90,radius_secondary:.241,temperature_ratio:.775,
  mass_ratio:.22,primary_mass:.88,primary_teff:8570};
const hot=predict(warm);
assert(hot?.model.every(x=>Number.isFinite(x)&&x>0));
assert.equal(hot.previewConfidence,'outside');
assert.deepEqual(hot.model,predict({...warm,epoch:1}).model);
for(const patch of [{primary_teff:8970},{inclination:88},{radius_secondary:.233},
  {mass_ratio:.245},{temperature_ratio:.82},{period:1.2013642},{primary_mass:.98}]){
  const next=predict({...warm,...patch});
  assert(next,JSON.stringify(patch));
  assert.notDeepEqual(next.model,hot.model);
}
for(const patch of [{irradiation:true},{radius_secondary:.27},{contact:true},
  {primary_teff:11000},{donor:'secondary'}])assert.equal(predict({...warm,...patch}),null);
const overlap={...warm,radius_secondary:.229,primary_teff:7075};
const blended=predict(overlap),coolOnly=makeCabbageRangePredictor({...spec,warmPrimaryDonor:null}),
  warmOnly=makeCabbageRangePredictor(spec.warmPrimaryDonor);
assert(blended && coolOnly(overlap) && warmOnly(overlap));
assert.notDeepEqual(blended.model,coolOnly(overlap).model);
assert.notDeepEqual(blended.model,warmOnly(overlap).model);
console.log('PASS warm primary-donor anchor, slider moves, overlap, and physical guards');

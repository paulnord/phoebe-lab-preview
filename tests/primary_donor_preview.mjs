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

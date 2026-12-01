import assert from 'node:assert/strict';
import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {makeCabbageRangePredictor} from '../site/experiment/cabbage-range-predict.mjs';
const params={contact:false,semidetached:false,donor:'secondary',inclination:85.20357,radius_primary:.0970656,
 radius_secondary:.0651305,temperature_ratio:.8106246,mass_ratio:.7187863,eccentricity:.0876321,
 omega:270.10797,period:3.01551968733,primary_mass:1.0692714,primary_teff:5095,fillout_factor:.2,
 distortion:false,irradiation:false};
const spec=JSON.parse(gunzipSync(fs.readFileSync(new URL('../site/experiment/cabbage-range-model.json.gz',import.meta.url))));
assert.deepEqual(Object.keys(spec.modes).sort(),['contact','detached','semi_secondary','sphere']);
const predict=makeCabbageRangePredictor(spec);
for(const distortion of [false,true]){
 const nominal={...params,distortion};
 const a=predict(nominal),b=predict({...nominal,inclination:86.2});
 assert(a&&b&&a.catalogRange&&a.previewConfidence==='outside');
 assert.equal(a.model.length,129);
 assert(a.model.every(v=>Number.isFinite(v)&&v>0));
 assert(a.model[64]>b.model[64]);
 assert.deepEqual(a.model,predict({...nominal,epoch:50000}).model);
}
for(const change of [{irradiation:true},{temperature_ratio:.45},{radius_primary:.5},{period:170},
 {contact:true,eccentricity:.05},{semidetached:true,donor:'primary',eccentricity:0}]){
 assert.equal(predict({...params,...change}),null,JSON.stringify(change));
}
console.log('PASS: trained fuzzy-red path, response and rejection guards');

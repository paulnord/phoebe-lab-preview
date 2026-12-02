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
 assert(a.model.length >= 129);
 assert(a.model.every(v=>Number.isFinite(v)&&v>0));
 assert(a.model[a.phases.indexOf(0)]>b.model[b.phases.indexOf(0)]);
 assert.deepEqual(a.model,predict({...nominal,epoch:50000}).model);
}
for(const change of [{irradiation:true},{temperature_ratio:.45},{radius_primary:.5},{period:170},
 {contact:true,eccentricity:.05},{semidetached:true,donor:'primary',eccentricity:0}]){
 assert.equal(predict({...params,...change}),null,JSON.stringify(change));
}
console.log('PASS: trained fuzzy-red path, response and rejection guards');

// Narrow eccentric secondary fits entirely between the original nodes.
const grazing={...params, inclination:88.727929,radius_primary:.016,
 radius_secondary:.016,temperature_ratio:1,mass_ratio:1,eccentricity:.2,
 omega:88.277895,period:70,primary_teff:6300,primary_mass:1.2};
const uniform=Array.from({length:129},(_,i)=>i/128-.5);
for(const distortion of [false,true]){
 const a=predict({...grazing,distortion});
 assert(a?.narrowEclipseGuide);
 assert(a.phases.every((v,i)=>i===0||v>a.phases[i-1]));
 assert(uniform.every(v=>a.phases.includes(v)));
 const bracket=a.phases.map((x,i)=>({x,f:a.model[i]})).filter(d=>d.x>=-.5&&d.x<=-.5+1/128);
 assert(bracket.length>12);
 assert(Math.min(...bracket.map(d=>d.f))<bracket[0].f-.025);
 assert(Math.min(bracket[0].f,bracket.at(-1).f)>.99);
}
const broad=predict({...params,inclination:88,eccentricity:0,radius_primary:.18,radius_secondary:.17});
assert(broad&&!broad.narrowEclipseGuide&&broad.model.length===129);
const heating=predict({...grazing,irradiation:true});
assert.equal(heating,null);

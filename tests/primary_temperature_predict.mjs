import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {makePrimaryTemperaturePredictor,temperatureFromCompleted} from '../site/experiment/primary-temperature-predict.mjs';

const spec=JSON.parse(readFileSync(new URL('../site/experiment/primary-temperature-model.json',import.meta.url)));
const predict=makePrimaryTemperaturePredictor(spec);
assert.ok(spec.tracks.some(g=>g.fixed.contact));
assert.ok(spec.tracks.some(g=>g.fixed.semidetached&&g.fixed.donor==='primary'));
assert.ok(spec.tracks.some(g=>g.fixed.semidetached&&g.fixed.donor==='secondary'));
assert.ok(spec.tracks.some(g=>g.fixed.irradiation));
for(const g of spec.tracks){
 const p={...g.fixed,inclination:g.inclinations[1],primary_teff:9000};
 const a=predict(p),b=predict({...p,primary_teff:15000});
 assert.equal(a.previewConfidence,'caution');
 assert.equal(a.primaryTemperatureTrack,true);
 assert.ok(a.model.every(x=>x>0&&Number.isFinite(x)));
 assert.ok(Math.max(...a.model.map((v,j)=>Math.abs(v-b.model[j])))>0.00005,g.name);
 assert.ok(predict({...p,primary_teff:g.temperatures[0]}));
 assert.ok(predict({...p,primary_teff:g.temperatures.at(-1)}));
 assert.equal(predict({...p,primary_teff:3500}),null);
 assert.equal(predict({...p,period:p.period*1.05}),null);
 assert.equal(predict({...p,inclination:g.inclinations[0]-1}),null);
 assert.ok(g.validation.every(v=>v.rms<.012&&v.peak<.035));
}
const p={...spec.tracks[0].fixed,inclination:83.6,primary_teff:6300};
const anchor={...predict(p),parameters:p};
const sketch=temperatureFromCompleted({...p,primary_teff:10000},anchor);
assert.equal(sketch.previewConfidence,'outside');
assert.ok(sketch.model.some((x,j)=>Math.abs(x-anchor.model[j])>.005));
assert.equal(temperatureFromCompleted({...p,primary_teff:10000,inclination:85},anchor),null);
assert.equal(temperatureFromCompleted({...p,primary_teff:10000,irradiation:true},anchor),null);
assert.equal(temperatureFromCompleted({...p,primary_teff:10000,temperature_ratio:.5},anchor),null);
console.log(spec.tracks.length,'native temperature grids and exact-anchored red guard passed.');

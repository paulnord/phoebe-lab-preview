import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {makeKicSurfacePredictor} from '../site/experiment/kic-surface-predict.mjs';
const spec=JSON.parse(readFileSync(new URL('../site/experiment/kic-surface-model.json',import.meta.url)));
const p={...spec.center,epoch:54954.135787,distortion:true,irradiation:true,contact:false,semidetached:false};
const predict=makeKicSurfacePredictor(spec);
const center=predict(p);
assert.equal(center.previewConfidence,'good');
assert.equal(center.surfaceMode,'tides and heating');
assert.equal(center.model.length,257);
assert.deepEqual(center.model,predict({...p,epoch:0}).model);
for(const k of Object.keys(spec.steps))for(const sign of [-1,1]){
  const endpoint=predict({...p,[k]:p[k]+sign*spec.steps[k]});
  assert.equal(endpoint?.previewConfidence,'caution');
  assert.ok(endpoint.model.every(y=>y>0&&Number.isFinite(y)));
  assert.notDeepEqual(endpoint.model,center.model);
  assert.equal(predict({...p,[k]:p[k]+sign*1.001*spec.steps[k]}),null);
}
for(const delta of [{radius_primary:.32},{contact:true},{semidetached:true},{irradiation:false},{distortion:false},
                    {inclination:86.4,omega:324},{primary_mass:NaN}])
  assert.equal(predict({...p,...delta}),null);
console.log('KIC surface preview: center, timing independence, 20 endpoints, physical gates and multiaxis cap passed.');
const red=delta=>predict({...p,...delta},true);
for(const delta of [{inclination:70},{inclination:45},{eccentricity:.45,omega:270},
  {primary_mass:4.5,period:4.7},{primary_teff:8000,temperature_ratio:.65},
  {mass_ratio:.35},{radius_primary:.245,radius_secondary:.205},
  {distortion:false},{irradiation:false}]){
  assert.equal(predict({...p,...delta}),null);
  const curve=red(delta);
  assert.equal(curve.previewConfidence,'outside');
  assert.equal(curve.kicSketch,true);
  assert.ok(curve.model.every(v=>v>0&&Number.isFinite(v)));
  assert.ok(Math.abs(curve.model[0]-curve.model.at(-1))<1e-10);
}
assert.ok(Math.min(...red({inclination:45}).model)>.98,'do not retain eclipses at low inclination');
assert.ok(Math.min(...red({inclination:79}).model)<.93,'retain eclipses when present');
for(const delta of [{radius_primary:.32},{radius_primary:-.01},{contact:true},{semidetached:true},
  {distortion:false,irradiation:false},{eccentricity:.65},{primary_mass:NaN}])assert.equal(red(delta),null);
const edge=red({inclination:86.4}), beyond=red({inclination:86.39999});
assert.equal(edge.previewConfidence,'caution');
assert.equal(beyond.previewConfidence,'outside');
assert.ok(Math.max(...edge.model.map((v,j)=>Math.abs(v-beyond.model[j])))<.00001);
console.log('Red preview: scope is opt-in, large changes move the geometry, and the physical gate and boundary blend passed.');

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

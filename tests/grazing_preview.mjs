import assert from 'node:assert/strict';
import fs from 'node:fs';
import {makeGrazingPredictor,grazingAt,modeOfGrazing} from '../site/experiment/grazing-predict.mjs';

// In addition to the withheld native-curve study, exercise the continuous
// slider path, periodic endpoint, disabled modes, and physics gates directly.
const spec=JSON.parse(fs.readFileSync(new URL('../site/experiment/grazing-calibration.json',import.meta.url)));
const predict=makeGrazingPredictor(spec);
const fixtures=JSON.parse(fs.readFileSync(new URL('../experiments/grazing/validation-fixtures.json',import.meta.url)));
const served = Object.values(spec.modes).filter(m=>m.accepted).length;
assert.ok(served>0);
const maximum=(a,k,phase)=>Math.max(...a.filter((_,i)=>Math.abs(phase[i])<.25===!k));
for(const {p} of fixtures){
  const accepted=spec.modes[modeOfGrazing(p)]?.accepted;
  if(!accepted){assert.equal(predict(p),null);continue;}
  const plot=predict(p);
  assert.ok(plot?.grazingGuide);
  assert.equal(plot.phases[0],-.5);
  assert.equal(plot.phases.at(-1),.5);
  assert.ok(Math.abs(plot.model[0]-plot.model.at(-1))<1e-12);
  assert.ok(plot.phases.length>129);
  assert.ok(plot.phases.every((q,i)=>!i||plot.phases[i-1]<q));
  assert.ok(plot.model.every(x=>Number.isFinite(x)&&x>0));
  assert.equal(predict({...p,irradiation:true}),null);
  assert.equal(predict({...p,eccentricity:.01}),null);
  assert.equal(predict({...p,contact:true}),null);
  assert.equal(predict({...p,period:.1}),null);
  assert.equal(predict({...p,radius_primary:.9,radius_secondary:.9}),null);
  const n=201;
  let last=[0,0], found=0, dark=0;
  for(let j=0;j<n;j++){
    const params={...p,inclination:p.inclination-2.8+2.9*j/(n-1)};
    const r=predict(params);
    if(!r)continue;
    const d=grazingAt(params,r.coeff,[0,.5]).depth;
    found++;if(d.every(x=>x===0))dark++;
    assert.ok(d.every((v,i)=>v>=last[i]-1e-12));
    last=d;
  }
  assert.ok(found>=30&&dark>0&&last.some(d=>d>0));
}
console.log('PASS: admitted grazing guides fade smoothly, resolve narrow dips and keep physical guards.');

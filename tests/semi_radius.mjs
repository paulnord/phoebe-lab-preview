import assert from 'node:assert/strict';
import fs from 'node:fs';
import {makeSemiRadiusPredictor,sessionRadiusCalibration,wideOrdinaryRadius} from '../site/experiment/semi-radius.mjs';
import {freeLobeRadius} from '../site/experiment/preview-confidence.mjs';

const spec=JSON.parse(fs.readFileSync(new URL('../site/experiment/semi-radius.json',import.meta.url)));
assert.equal(sessionRadiusCalibration(spec),spec);
assert.equal(sessionRadiusCalibration({...spec,passband:'Johnson:B'}),null);
assert.equal(sessionRadiusCalibration({...spec,tracks:[{fixed:{}}]}),null);
assert.equal(sessionRadiusCalibration({...spec,tracks:[{...spec.tracks[0],errors:[]}]}),null);
const predict=makeSemiRadiusPredictor(spec);
const base={semidetached:true,contact:false,eccentricity:0};
for(const track of spec.tracks){
  const {radii,curves,fixed}=track;
  const key=fixed.donor==='primary'?'radius_secondary':'radius_primary';
  const p={...base,...fixed,[key]:radii[0]};
  assert.deepEqual(predict(p).model,curves[0]);
  assert.equal(predict({...p,[key]:radii.at(-1)+.00001}),null);
  assert.equal(predict({...p,mass_ratio:p.mass_ratio-.01}),null);
  assert.equal(predict(p,'Cousins:R'),null);
  assert.equal(predict({...p,irradiation:!p.irradiation}),null);
  assert.ok(radii.at(-1)<freeLobeRadius(p.mass_ratio,p.donor));
  for(let i=0;i<radii.length-1;i++){
    const check=track.checks[i],weight=(check-radii[i])/(radii[i+1]-radii[i]);
    const [rms,peak]=track.errors[i];
    const approx=predict({...p,epoch:2454588,[key]:check});
    if(rms>spec.rmsLimit||peak>spec.peakLimit){assert.equal(approx,null);continue;}
    assert.ok(approx.semiRadius && approx.phases.length===257 && approx.model.every(v=>Number.isFinite(v)&&v>0));
    assert.ok(Math.abs(approx.model[128]-(curves[i][128]*(1-weight)+curves[i+1][128]*weight))<1e-12);
  }
}
const low=spec.tracks.find(t=>t.fixed.mass_ratio===.2);
assert.equal(low.radii.at(-1),.5);
assert.ok(predict({...base,...low.fixed,radius_primary:.5}).semiRadius);
const typical={...base,...low.fixed,radius_primary:.46,mass_ratio:.28};
assert.equal(wideOrdinaryRadius(typical),true);
assert.equal(wideOrdinaryRadius({...typical,radius_primary:.5}),false);
assert.equal(wideOrdinaryRadius({...typical,inclination:35}),false);
assert.equal(wideOrdinaryRadius({...typical,donor:'primary',mass_ratio:1.45,radius_secondary:.38}),true);
console.log('Semi-detached radius interpolation, passband, donor and wider model domains passed.');

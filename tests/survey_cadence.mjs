import assert from 'node:assert/strict';
import {integrateCurve} from '../site/assets/cadence.mjs';
import {bandSupported,CLASSIC_BANDS,MODEL_BANDS,observedLabel,pairedBandPreset} from '../site/assets/passband.mjs';
const phases=[-.5,-.25,0,.25,.5];
const triangular={phases,model:[.5,1,.75,1,.5]};
assert.equal(integrateCurve(triangular,0,1),triangular);
const short=integrateCurve(triangular,8640,1);
assert.ok(Math.abs(short.model[0]-.55)<1e-12);
assert.ok(Math.abs(short.model[2]-.775)<1e-12);
assert.ok(Math.abs(short.averageAt(.49)-short.averageAt(-.51))<1e-12);
assert.ok(Math.abs(integrateCurve(triangular,8640,2).model[0]-.525)<1e-12);
assert.ok(integrateCurve(triangular,86400,1).model.every(y=>Math.abs(y-.8125)<1e-12));
assert.equal(CLASSIC_BANDS.length,13);
assert.equal(MODEL_BANDS.length,17);
assert.deepEqual(new Set(MODEL_BANDS),new Set([...CLASSIC_BANDS,'Cousins:R','SDSS:u','SDSS:i','SDSS:z']));
for (const b of MODEL_BANDS.filter(b=>b!=='Johnson:V')) {
  assert.ok(bandSupported(b,{},true,{}));
  assert.ok(!bandSupported(b,{},false,{}));
  assert.ok(!pairedBandPreset({observed_passband:b}));
}
assert.equal(observedLabel({name:'Th 3-15 · K2 Campaign 11b',atlas_id:'th315',model_disabled:true}),'K2');
console.log('Periodic exposure math, 17 native filters, 13 preview filters and K2 labels passed.');

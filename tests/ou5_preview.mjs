import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import {MODEL_BANDS,OU5_BANDS,bandSupported} from '../site/assets/passband.mjs';
import {compareOu5,previewSample} from '../site/assets/ou5-preview.mjs';
import {exposureMean} from '../site/assets/cadence.mjs';

const root=new URL('../site/experiment/ou5/',import.meta.url);
const index=JSON.parse(readFileSync(new URL('manifest.json',root)));
const targets=new Set([...MODEL_BANDS,...OU5_BANDS]);
assert.equal(targets.size,23);
assert.deepEqual(new Set(Object.keys(index.bands)),targets);
const triangle={phases:[-.5,0,.5],model:[.5,1,.5]};
const mean=exposureMean(triangle,1);
assert.ok(Math.abs(mean(.5,8640)-.525)<1e-13);
assert.ok(Math.abs(mean(0,17280)-.95)<1e-13);

let count=0;
for(const band of targets){
  const file=index.bands[band];
  const buffer=readFileSync(new URL(file.name,root));
  assert.equal(createHash('sha256').update(buffer).digest('hex'),file.sha256);
  const native=new Float32Array(buffer.buffer,buffer.byteOffset,buffer.length/4);
  assert.equal(native.length,512*file.count);
  assert.equal(file.weighting,band.startsWith('2MASS:')?'energy':'photon');
  for(const source of OU5_BANDS){
    const dataset=JSON.parse(readFileSync(new URL('../../examples/ou5-int-wfc-'+source.at(-1)+'.json',root)));
    const p={...dataset.starting_parameters,omega:90,model_passband:band};
    assert.ok(bandSupported(band,p,true,dataset));
    assert.equal(bandSupported(band,p,true,{}),MODEL_BANDS.includes(band));
    const spec=index.presets[source];
    assert.equal(spec.angles.length,41);
    const base=previewSample(index,native,source,p,band);
    assert.equal(base.sampleInclination,82.1);
    for(const inclination of spec.angles){
      const curve=previewSample(index,native,source,{...p,inclination},band);
      assert.equal(curve.passband,band);
      assert.equal(curve.sampleInclination,inclination);
      assert.equal(curve.nearestSample,false);
      const start=512*(spec.offset+spec.angles.indexOf(inclination));
      assert.deepEqual(curve.model.slice(0,512),Array.from(native.subarray(start,start+512)));
      assert.equal(curve.model[0],curve.model[512]);
      count++;
    }
    const q=previewSample(index,native,source,{...p,inclination:82.12},band);
    if(source===band){
      assert.ok(q.interpolated && !q.nearestSample);
      assert.equal(q.sampleInclination,82.12);
      assert.notDeepEqual(q.model,base.model);
      const local=file.local;
      assert.equal(createHash('sha256').update(buffer.subarray(0,local.center*512*4)).digest('hex'),
        file.inclination_sha256);
      // Each single-control endpoint must reproduce the corresponding
      // PHOEBE calculation. The physical controls can also move together.
      for(const [key,axis] of Object.entries(local.controls)){
        for(const [side,offset] of [['low','minus'],['high','plus']]){
          const trial=previewSample(index,native,source,{...p,[key]:axis[side]},band);
          const start=512*(axis[offset]+local.anchors.indexOf(82.1));
          assert.ok(trial.interpolated && trial.model.slice(0,512).every(
            (y,j)=>Math.abs(y-native[start+j])<1e-12));
        }
        for(const value of [axis.low-.00001,axis.high+.00001])
          assert.equal(previewSample(index,native,source,{...p,[key]:value},band),null);
      }
      for(const inclination of [77.1,78,82.11,86,87.1]){
        for(const omega of [0,45,90,180,270,315]){
          const changed={...p,inclination,omega,eccentricity:.002,primary_teff:67500,
                         mass_ratio:.461,radius_secondary:.288,period:p.period+.0001};
          const trial=previewSample(index,native,source,changed,band);
          assert.ok(trial.interpolated && trial.model.every(y=>Number.isFinite(y)&&y>0));
          assert.equal(trial.model[0],trial.model[512]);
        }
      }
    }else{
      assert.ok(q.nearestSample);
      assert.equal(q.sampleInclination,82.1);
      assert.equal(previewSample(index,native,source,{...p,primary_teff:67500},band),null);
    }
    for(const diff of [{inclination:77},{inclination:87.2},{eccentricity:.007},{primary_teff:75000},{mass_ratio:.39},
      {hot_atmosphere:'blackbody'},{irradiation:false},{period:.41}]){
      assert.equal(previewSample(index,native,source,{...p,...diff},band),null);
    }
    // With a known scale and distinct exposures, only the two off-eclipse
    // points set the normalization. The central point cannot affect the model.
    const phase=[-.499,-.25,0,.25],exposures=[12,80,100,250],magSigma=[.04,.02,.02,.04];
    const average=exposureMean(base,p.period);
    const flux=phase.map((t,i)=>1.321*average(t,exposures[i]));
    const pred=compareOu5(base,{phase,exposures,magSigma,flux},p.period);
    assert.ok(pred.comparison.residual.every(e=>Math.abs(e)<1.e-11));
    assert.equal(pred.model.length,513);
    flux[2]+=2;
    const changed=compareOu5(base,{phase,exposures,magSigma,flux},p.period);
    assert.deepEqual(changed.model,pred.model);
    assert.ok(Math.abs(changed.comparison.residual[2]-2)<1e-11);
  }
}
console.log(count,'native preview samples passed across all Ou 5 presets and model filters.');

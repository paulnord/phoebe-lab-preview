import assert from 'node:assert/strict';
import {conjunction, meshAdvice, nativeTarget} from '../site/assets/mesh-guidance.mjs';
import {applyGrazing, correctionRegion} from '../site/experiment/classic-multiband/grazing.mjs';
import {grazingModels} from '../site/experiment/classic-multiband/grazing-models.mjs';
import {CLASSIC_BANDS} from '../site/assets/passband.mjs';
import {methodsFor} from '../site/experiment/classic-multiband/availability.mjs';

assert.deepEqual(Object.keys(grazingModels),CLASSIC_BANDS);
for(const b of CLASSIC_BANDS) {
  for(const family of ['detached','contact','semi_primary','semi_secondary','blackbody','tmap_sdO'])
    assert(methodsFor(b,family).includes('direct'));
  if(grazingModels[b])assert.match(grazingModels[b].sha256,/^[a-f0-9]{64}$/);
}
const p={contact:false,semidetached:false,distortion:true,irradiation:false,donor:'primary',
  eccentricity:.1755021227709949,inclination:83.45153110840336,mass_ratio:.6197064324353788,
  omega:58.72411988675594,period:4.173107800572989,primary_mass:1.8079264512101485,
  primary_teff:4894.826840293929,radius_primary:.060240778983064666,
  radius_secondary:.07625406940983913,temperature_ratio:.7870130599084443};
const g=conjunction(p,true);
assert(Math.abs(g.impact-.9526093977689742)<1e-9);
assert(conjunction(p,false).impact<.8);
assert.equal(correctionRegion(p).weight,1);
assert.equal(correctionRegion({...p,omega:p.omega+180}).secondary,false);
for(const extra of [{hot_atmosphere:'blackbody'},{companion_atmosphere:'blackbody'},
  {contact:true},{semidetached:true},{native_physical_inputs:true},{primary_teff:26000},
  {eccentricity:.05},{inclination:90},{inclination:65}])
  assert.equal(correctionRegion({...p,...extra}),null);
assert.equal(meshAdvice(p,1000,129).action,'Use 8,000 triangles and 513 phases');
assert.equal(meshAdvice(p,4000,513).action,'Use 8,000 triangles');
assert.equal(meshAdvice(p,16000,129).action,'Use 513 phases');
assert.equal(meshAdvice(p,8000,513),null);
for(const extra of [{contact:true},{semidetached:true},{inclination:90},{inclination:50}])
  assert.equal(meshAdvice({...p,...extra},400,129),null);
const circular={...p,eccentricity:0,radius_primary:.1,radius_secondary:.1};
const incidence=b=>({...circular,inclination:Math.acos(b*.2)*180/Math.PI});
assert.equal(meshAdvice(incidence(1.02),400,513).title,'Possible grazing eclipse');
assert.equal(meshAdvice(incidence(1.06),400,513),null);
const tiny={...circular,inclination:90,radius_primary:.015,radius_secondary:.015};
assert.equal(meshAdvice(tiny,400,513).title,'Narrow eclipse');
assert.equal(nativeTarget(p,'preview',null),400);
assert.equal(nativeTarget({...p,contact:true},'preview',null),800);
assert.equal(nativeTarget({...p,hot_atmosphere:'blackbody'},'preview',null),600);
assert.equal(nativeTarget(p,'refined',null),1500);
assert.equal(nativeTarget(p,'refined',4000),4000);
const curve={passband:'Johnson:V',multiband:'direct',model:Array(513).fill(1)};
assert.equal(applyGrazing(null,p,null),null);
assert.equal(applyGrazing(curve,p,null),null);
assert.equal(applyGrazing(curve,p,{band:'Johnson:U'}),null);
assert.equal(applyGrazing(curve,circular,null),curve);
console.log('Passed both conjunctions, grazing and near misses, limits, mesh presets and failure handling.');

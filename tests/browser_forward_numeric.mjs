// Run with Node 22+; imports the same modules and inference-only files served to the Colab iframe.
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import {openPreviews} from '../site/experiment/four-preview/network.mjs';

globalThis.fetch=async url=>new Response(await readFile(url));
const engine=await openPreviews();
const reference=JSON.parse(await readFile(new URL('./four-preview-reference.json',import.meta.url)));
const models=Object.keys(engine.manifest.models);
await Promise.all(models.map(model=>engine.load(model)));
let maxInput=0,maxFlux=0;
for (const ref of Object.values(reference.development)) {
  const x=engine.encode(ref.parameters,ref.quality,'Johnson:V');
  for(let i=0;i<x.length;i++) {
    const mesh=engine.settings.feature_names[i]==='observation.triangles_per_star' && ref.archived_triangles===1000;
    if (mesh) assert.equal(x[i],1500);
    else maxInput=Math.max(maxInput,Math.abs(x[i]-ref.feature_vector[i]));
  }
  for (const model of models) {
    const flux=engine.forward(model,ref.feature_vector);
    assert.equal(flux.length,512);
    reference.indices_from_phase_zero.forEach((idx,j)=>{
      maxFlux=Math.max(maxFlux,Math.abs(flux[idx]-ref.expected[model][j]));
    });
  }
}
assert.ok(maxInput<1e-9,`Input discrepancy ${maxInput}`);
assert.ok(maxFlux<2e-6,`Checkpoint discrepancy ${maxFlux}`);
const ordinary=reference.development['detached-ck2004'].parameters;
assert.throws(()=>engine.encode({...ordinary,inclination:undefined},'preview','Johnson:V'),/inclination/);
assert.throws(()=>engine.encode(ordinary,'preview','Gaia:G'),/Johnson V/);
assert.throws(()=>engine.encode({...ordinary,semidetached:true,donor:'secondary',mass_ratio:1.5,radius_primary:.49},'preview','Johnson:V'),/Roche/);
console.log(`Six native input vectors and four GPU checkpoints passed. Maximum differences ${maxInput} (features), ${maxFlux} (flux).`);

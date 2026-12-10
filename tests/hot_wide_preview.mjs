import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {guardedPreview, supportKey} from '../site/experiment/hot-wide/preview.mjs';

const site = new URL('../site/', import.meta.url);
const read = name => readFileSync(new URL(name,site));
const data = name => JSON.parse(read(name));
const packed = name => JSON.parse(gunzipSync(read('experiment/hot-wide/'+name)));
const spec = packed('candidate.json.gz'), policy = packed('native-support.json.gz');
const wide = guardedPreview(spec,policy);
const abell = data('examples/hot-synthetic-abell46-V.json');
const p = abell.starting_parameters;
const predict = (dataset, params, hashes=spec.tables, liveSupport) =>
  wide.predict(dataset,params,hashes,supportKey(dataset,params),liveSupport);

assert.ok(['good','caution'].includes(predict(abell,p).previewConfidence));
assert.equal(predict(abell,{...p,primary_mass:p.primary_mass+.00003}).previewConfidence,'outside');
assert.equal(predict(abell,p,{},true),null);
assert.equal(predict(abell,p,spec.tables,false),null);
for (const name of ['ou5','hen211','abell63']) {
  const demo = data('examples/hot-synthetic-'+name+'-V.json');
  assert.equal(predict(demo,demo.starting_parameters).previewConfidence,'outside');
}
for (const name of ['hot-atlas-ou5-g.json','hot-atlas-hen2155-Hbc.json']) {
  const observed = data('examples/'+name);
  assert.equal(predict(observed,observed.starting_parameters),null);
}
for (const row of policy.refused) {
  const [atlas_id,hot_atmosphere,...values] = row;
  const params = {...p,hot_atmosphere,hot_loghefrac:values.at(-2),omega:values.at(-1)};
  policy.fields.forEach((field,i)=>{params[field]=values[i];});
  const d = {atlas_id,native_passband:'Johnson:V'};
  assert.ok(wide.refused(supportKey(d,params)));
  assert.equal(predict(d,params,spec.tables,true),null);
}
console.log('Hot-star confidence, filters, missing tables and recorded native refusals passed.');

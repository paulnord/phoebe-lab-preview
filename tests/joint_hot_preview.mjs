import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {basename} from 'node:path';
import {gunzipSync, gzipSync} from 'node:zlib';
import {loadHotWidePreview, supportKey} from '../site/experiment/hot-wide/preview.mjs';

const site = new URL('../site/', import.meta.url);
const json = name => JSON.parse(readFileSync(new URL(name, site)));
const m31 = json('examples/observed-m31.json');
const abell = json('examples/hot-synthetic-abell46-V.json');
const tmap = m31.starting_parameters;
const blackbody = {...tmap, hot_atmosphere: 'blackbody'};
const hashes = json('experiment/hot-wide/validation.json').table_sha256;
const requests = [];
let badFile;
globalThis.fetch = async url => {
  requests.push(url.pathname);
  const bytes = readFileSync(url);
  if (basename(url.pathname) === badFile) {
    return new Response(gzipSync(Buffer.concat([gunzipSync(bytes), Buffer.from(' ')])));
  }
  return new Response(bytes);
};
const predict = (runtime, dataset, parameters, tables=hashes, native) =>
  runtime.predict(dataset, parameters, tables, supportKey(dataset,parameters), native);

const released = await loadHotWidePreview();
assert.equal(predict(released,m31,tmap), null);
assert.ok(!requests.some(url => url.includes('/joint/')));
assert.notEqual(supportKey(m31,tmap),supportKey(abell,tmap));

globalThis.PHOEBE_COLAB_NATIVE = {jointHot:true};
const joint = await loadHotWidePreview();
for (const params of [tmap, blackbody, {...tmap, inclination:75.65}, abell.starting_parameters]) {
  assert.equal(supportKey(m31,params),supportKey(abell,params));
  const curve = predict(joint,m31,params);
  assert.equal(curve?.jointHot,true);
  assert.deepEqual(predict(joint,abell,params),curve);
  assert.equal(predict(joint,abell,params,hashes,false),null);
}
assert.equal(predict(joint,m31,tmap).previewConfidence,'good');
assert.equal(predict(joint,m31,blackbody).previewConfidence,'good');
for (const ds of [{...m31,model_passband_proxy:false},{...m31,native_passband:'EFOSC2:#743'},
                  {...abell,model_disabled:true},{...abell,native_preview_blocked:true},{...abell,atlas_id:'hen2155'}]) {
  assert.equal(predict(joint,ds,tmap),null);
}
for (const change of [{hot_loghefrac:-.5},{contact:true},{semidetached:true},{eccentricity:.01},
                      {radius_secondary:.40},{distortion:false},{irradiation:false}]) {
  assert.equal(predict(joint,m31,{...tmap,...change}),null);
}
for (const name of Object.keys(hashes)) {
  assert.equal(predict(joint,m31,tmap,{...hashes,[name]:'wrong'}),null);
}
const policy = JSON.parse(gunzipSync(readFileSync(new URL('experiment/hot-wide/native-support.json.gz',site))));
for (const [star,mode,...tuple] of policy.refused) {
  const p = {...tmap,hot_atmosphere:mode,hot_loghefrac:tuple.at(-2),omega:tuple.at(-1)};
  policy.fields.forEach((name,i) => {p[name]=tuple[i];});
  for (const d of [m31,{...abell,atlas_id:star}]) {
    assert.ok(joint.refused(supportKey(d,p)));
    assert.equal(predict(joint,d,p,hashes,true),null);
  }
}
for (badFile of ['weights.json.gz','policy.json.gz']) {
  await assert.rejects(loadHotWidePreview(),/fingerprint mismatch/);
}
console.log('Joint curves and tiers follow physical inputs across examples. Both atmospheres, native vetoes, default routing and asset fingerprints passed.');

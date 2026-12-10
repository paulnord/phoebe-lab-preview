import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {pathToFileURL} from 'node:url';
import {resolve} from 'node:path';
import {homedir} from 'node:os';
import {isDeepStrictEqual} from 'node:util';
import {loadHotWidePreview, supportKey} from '../../site/experiment/hot-wide/preview.mjs';
import {hotPreview} from '../../site/assets/hot-local-preview.mjs';
import {geometryPhysicalReason} from '../../site/experiment/preview-confidence.mjs';

const site=new URL('../../site/',import.meta.url);
const read=name=>JSON.parse(fs.readFileSync(new URL(name,site)));
const tableHashes=read('experiment/hot-wide/validation.json').table_sha256;
const local=read('examples/hot-preview-models.json').models;
const bridgeRoot=process.env.M31_EXPERIMENT ?? resolve(homedir(),'phoebe-m31-bridge/experiments/m31-bridge');
const {bridgePreview}=await import(pathToFileURL(resolve(bridgeRoot,'bridge-preview.mjs')));
const priorSpec=JSON.parse(gunzipSync(fs.readFileSync(resolve(bridgeRoot,'results/bridge-candidate.json.gz'))));
globalThis.fetch=async url=>new Response(fs.readFileSync(url));
const incumbent=await loadHotWidePreview();
globalThis.PHOEBE_COLAB_NATIVE={jointHot:true};
const joint=await loadHotWidePreview();
const compact=c=>c?{ph:c.phases,y:c.model,tier:c.previewConfidence,source:c.jointHot?'joint':c.m31Bridge?'bridge':c.hotLocal?'local':'wide'}:null;
const m31=read('examples/observed-m31.json');
const ds=id=>id==='m31'?m31:{atlas_id:id,synthetic:true,native_passband:'Johnson:V'};
function oldCurve(d,p) {
  const key=supportKey(d,p,false);
  if (!key || d.native_preview_blocked || d.atlas_id==='hen2155' || geometryPhysicalReason(p) || incumbent.refused(key)) return null;
  return hotPreview(local,d,p,tableHashes) ?? incumbent.predict(d,p,tableHashes,key);
}
const inputs=JSON.parse(fs.readFileSync(0,'utf8'));
for (const r of inputs) {
  const p={omega:90,contact:false,semidetached:false,...r.parameters}, d=ds(r.star);
  const baseline=oldCurve(d,p);
  let prior=baseline;
  if (!prior && d.atlas_id==='m31' && p.hot_atmosphere==='tmap_sdO') {
    const b=bridgePreview(priorSpec,d,p,tableHashes,null,undefined,incumbent.refused(supportKey(d,p,false)));
    if (b && ['good','caution'].includes(b.previewConfidence)) prior=b;
  }
  const t=performance.now();
  const candidate=joint.predict(d,p,tableHashes,supportKey(d,p,true));
  const elapsed=performance.now()-t;
  const stars=['m31','g2837','abell46','abell63','ou5'];
  if(p.hot_atmosphere==='blackbody')stars.push('hen211');
  const ref=stars.includes(r.star)?candidate:joint.predict(ds('g2837'),p,tableHashes,supportKey(ds('g2837'),p,true));
  let compared=0;
  for(const star of stars){
    if(star===r.star)continue;
    const other=ds(star);
    const pred=joint.predict(other,p,tableHashes,supportKey(other,p,true));
    if(!isDeepStrictEqual(ref,pred))throw Error(r.id+' differs on '+star);
    compared++;
  }
  process.stdout.write(JSON.stringify({id:r.id,baseline:compact(baseline),separate:compact(prior),
    joint:compact(candidate),ms:elapsed,identity:compared})+'\n');
}

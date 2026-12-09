// Run after validate.py. Flux errors are fractions of the native curve median.
import fs from 'node:fs';
import path from 'node:path';
import zlib from 'node:zlib';
import {predict} from '../../site/experiment/ordinary/model.mjs';
import {wideOrdinaryRadius} from '../../site/experiment/semi-radius.mjs';

const cache=process.argv[2];
const ordinary=new URL('../../site/experiment/ordinary/',import.meta.url);
const lock=JSON.parse(fs.readFileSync(new URL('selection-lock.json',ordinary)));
const results={};
function stats(values){
  const v=values.sort((a,b)=>a-b);
  return Object.fromEntries([['median',.5],['p95',.95],['max',1]].map(([name,p])=>[name,v[Math.ceil(p*v.length)-1]]));
}
for(const donor of ['primary','secondary']){
  const mode='semi_'+donor,rule=lock.selected[mode];
  const spec=JSON.parse(zlib.gunzipSync(fs.readFileSync(new URL('candidate-'+rule.label+'.json.gz',ordinary))));
  for(const cohort of ['development','holdout']){
    const rms=[],peak=[];
    let refused=0,unavailable=0;
    for(let i=0;i<32;i++){
      const file=path.join(cache,`${donor}-${cohort}-${String(i).padStart(2,'0')}.json`);
      const {p,flux,error}=JSON.parse(fs.readFileSync(file));
      if(error){refused++;continue;}
      const preview=wideOrdinaryRadius(p) && predict(spec,mode,p);
      if(!preview || preview.distance>rule.policy[1]){unavailable++;continue;}
      const delta=preview.flux.map((v,j)=>v-flux[j]);
      rms.push(Math.sqrt(delta.reduce((sum,v)=>sum+v*v,0)/delta.length));
      peak.push(Math.max(...delta.map(Math.abs)));
    }
    results[donor+'_'+cohort]={attempted:32,compared:rms.length,nativeRefused:refused,
      outsidePreview:unavailable,rms:stats(rms),peak:stats(peak)};
  }
}
console.log(JSON.stringify(results,null,2));

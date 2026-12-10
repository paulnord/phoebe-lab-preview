/* Test shipped JS (not the fitted Python array): no extrapolation, correct
   physical/donor routing, independent normalized flux and inclination response. */
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {makeObservedRangePredictor,inputFor,modeOf} from '../../site/experiment/observed-range-predict.mjs';
const [artifact,run,anchors]=process.argv.slice(2);
const spec=JSON.parse(gunzipSync(fs.readFileSync(artifact)));
const table=JSON.parse(fs.readFileSync(new URL('../../site/study/table.json',import.meta.url)));
const predict=makeObservedRangePredictor(spec,table);
const rms=a=>Math.sqrt(a.reduce((s,v)=>s+v*v,0)/a.length);
const diff=(a,b)=>a.map((v,j)=>v-b[j]);
const read=f=>fs.readFileSync(f,'utf8').trim().split('\n').filter(Boolean).map(s=>JSON.parse(s));
const total={};
function input(mode,row){
 const {p}=row;
 const vals={...p,contact:mode==='contact',semidetached:mode.startsWith('semi_'),donor:mode.endsWith('primary')?'primary':'secondary',
  fillout_factor:p.shape??.25,distortion:false,irradiation:false};
 if(vals.semidetached){
  const r=vals.donor==='primary'?'radius_secondary':'radius_primary';
  // Recover the native radius/separation from the shape coordinate and the
  // shipped table. This deliberately exercises app-side radius parsing.
  const lobes=spec.lobes;
  let i=lobes.findIndex(a=>a[0]>=p.mass_ratio);
  i=Math.min(lobes.length-1,Math.max(1,i));
  const [[q0,R0,S0],[q1,R1,S1]]=lobes.slice(i-1,i+1);
  const t=(p.mass_ratio-q0)/(q1-q0);
  const l=r==='radius_primary'?R0+t*(R1-R0):S0+t*(S1-S0);
  vals[r]=p.shape*l;
  const c=inputFor(mode,vals,lobes);
  assert.ok(Math.abs(c.shape-p.shape)<1e-12);
 }
 return vals;
}
for(const [mode,m] of Object.entries(spec.modes)){
 const rows=read(run+'/'+mode+'.jsonl').filter(r=>r.id.startsWith('test:')&&r.flux);
 const errors=[];
 for(const row of rows){
  const p=input(mode,row); assert.equal(modeOf(p),mode);
  assert.equal(predict({...p,irradiation:true}),null);
  const v=predict(p);if(!v)continue;
  assert.ok(v.observedRange&&v.previewConfidence==='caution');
  assert.equal(v.model.length,129);
  assert.equal(predict({...p,inclination:100}),null);
  const error=rms(diff(v.model,row.flux));
  assert.ok(Number.isFinite(error));errors.push(error);
 }
 errors.sort((a,b)=>a-b);
 assert.ok(errors.length>=.7*rows.length,mode+' coverage');
 assert.ok(errors.reduce((s,x)=>s+x,0)/errors.length<=.01,mode+' mean error');
 total[mode]={test:rows.length,covered:errors.length,mean_rms:errors.reduce((s,x)=>s+x,0)/errors.length,p95_rms:errors[Math.floor(.95*(errors.length-1))]};
}
if(anchors){
 const groups={};
 for(const row of read(anchors)){
  const [name,d]=row.id.split(':');
  (groups[name]??={mode:row.mode,points:{}}).points[d]=row;
 }
 total.inclination_anchors={};
 for(const [name,{mode,points}] of Object.entries(groups)){
  const first=points['-1'],last=points['1'],mid=points['0'];
  if(!first?.flux||!last?.flux||!mid?.flux){total.inclination_anchors[name]={native:'incomplete'};continue;}
  const p=predict(input(mode,first)),q=predict(input(mode,last)),r=predict(input(mode,mid));
  if(!p||!q||!r){total.inclination_anchors[name]={native:'finite',preview:'declines'};continue;}
  const dx=diff(last.flux,first.flux),dy=diff(q.model,p.model);
  total.inclination_anchors[name]={native:'finite',preview:'finite',center_RMS:rms(diff(r.model,mid.flux)),response_RMS:rms(diff(dy,dx)),
   matched_resolution:first.ntri===last.ntri};
 }
}
console.log(JSON.stringify(total,null,2));

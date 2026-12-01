import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {makeCabbageRangePredictor,modeFor,physicalInput,atmosphereSupport} from '../../site/experiment/cabbage-range-predict.mjs';
import {geometryPhysicalReason} from '../../site/experiment/preview-confidence.mjs';
const rows=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const spec=JSON.parse(gunzipSync(fs.readFileSync(process.argv[3])));
const predict=makeCabbageRangePredictor(spec);
const result=rows.map(row=>{
 const raw=row.p,m=modeFor(raw),p=physicalInput(m,raw),candidate=spec.modes[m];
 const red=!!predict(raw);
 const reason=red?'admitted':geometryPhysicalReason(raw)?'geometry guard':!candidate?'no trained mode':
   Object.entries(candidate.bounds).some(([k,[a,b]])=>!Number.isFinite(p[k])||p[k]<a||p[k]>b)?'outside trained parameter bounds':
   !atmosphereSupport(m,p)||p.primary_teff*p.temperature_ratio>15000?'outside atmosphere guard':'outside joint training support';
 return {id:row.id,red,reason,spherical:row.mode==='detached'&&!!predict({...raw,distortion:false})};
});
console.log(JSON.stringify(result));

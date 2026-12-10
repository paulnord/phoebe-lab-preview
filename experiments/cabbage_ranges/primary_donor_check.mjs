import fs from 'node:fs';
import assert from 'node:assert/strict';
import {makeCabbageRangePredictor} from '../../site/experiment/cabbage-range-predict.mjs';
const model=makeCabbageRangePredictor(JSON.parse(fs.readFileSync(new URL('../../site/experiment/primary-donor-neighborhood.json',import.meta.url))));
const validation=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
for(const {p,flux} of validation){
 const curve=model(p);
 assert.ok(curve);
 assert.equal(flux.length,513);
 const ref=[...flux].sort((a,b)=>a-b)[256];
 const native=flux.map(v=>v/ref);
 const pred=native.map((_,i)=>{
   const j=Math.floor(i/4),u=i/4-j;
   return curve.model[j]*(1-u)+(curve.model[j+1]??curve.model[j])*u;
 });
 const residual=pred.map((v,i)=>v-native[i]);
 const rms=Math.sqrt(residual.reduce((s,v)=>s+v*v,0)/residual.length);
 const peak=Math.max(...residual.map(Math.abs));
 const depth=(y,half)=>1-Math.min(...y.filter((_,i)=>half?i<70||i>442:Math.abs(i-256)<70));
 const depthErrors=[false,true].map(half=>Math.abs(depth(pred,half)-depth(native,half)));
 console.log(JSON.stringify({primary_teff:p.primary_teff,inclination:p.inclination,radius_secondary:p.radius_secondary,rms,peak,depthErrors}));
 assert.ok(rms<.02 && peak<.055 && depthErrors.every(e=>e<.035));
}

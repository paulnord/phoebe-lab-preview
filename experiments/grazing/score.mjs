import fs from 'node:fs';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
import {makeGrazingPredictor,grazingAt,modeOfGrazing} from '../../site/experiment/grazing-predict.mjs';

const [nativeFile,modelFile,reportFile]=process.argv.slice(2);
const input=fs.readFileSync(nativeFile,'utf8').trim().split('\n').map(JSON.parse);
const refs=input.filter(r=>r.split===(process.argv.includes('--confirm')?'confirm':'test')&&r.flux).sort((a,b)=>a.id.localeCompare(b.id));
const spec=JSON.parse(fs.readFileSync(modelFile,'utf8'));
const predictor=makeGrazingPredictor(spec,{allowExperimental:true});
const legacy=spawnSync(process.execPath,[fileURLToPath(new URL('../cabbage_ranges/audit66.mjs',import.meta.url)),'--blackbody','--long-contact','--curves'],{input:JSON.stringify(refs),encoding:'utf8',maxBuffer:24e6});
if(legacy.status!==0)throw Error(legacy.stderr);
const baseline=JSON.parse(legacy.stdout);
const deployed=process.argv.includes('--routed') ? spawnSync(process.execPath,
  [fileURLToPath(new URL('../cabbage_ranges/audit66.mjs',import.meta.url)),'--blackbody','--long-contact','--curves','--grazing'],
  {input:JSON.stringify(refs),encoding:'utf8',maxBuffer:24e6}) : null;
if(deployed&&deployed.status!==0)throw Error(deployed.stderr);
const routed=deployed?JSON.parse(deployed.stdout):null;
const quantile=(seq,q)=>{
  const r=[...seq].sort((a,b)=>a-b),f=(r.length-1)*q,j=Math.floor(f);
  return r.length?r[j]+(r[Math.min(j+1,r.length-1)]-r[j])*(f-j):null;
};
const interpolate=(x,y,t)=>{
  if(t<=x[0])return y[0];if(t>=x.at(-1))return y.at(-1);
  let a=0,b=x.length-1;
  while(b-a>1){const i=(a+b)>>1;if(x[i]>t)b=i;else a=i;}
  return y[a]+(y[b]-y[a])*(t-x[a])/(x[b]-x[a]);
};
const wrap=t=>t-Math.floor(t+.5);
const rms=r=>Math.sqrt(r.reduce((a,b)=>a+b*b,0)/r.length);
const uniform=Array.from({length:49},(_,i)=>i/48-.5);
const max=r=>Math.max(...r), med=a=>quantile(a,.5);
function normalizedNative(r){
  const factor=med(uniform.map(t=>interpolate(r.phases,r.flux,t)));
  return r.flux.map(x=>x/factor);
}
const out=[];
for(let j=0;j<refs.length;j++){
  const r=refs[j], mode=modeOfGrazing(r.p), model=predictor(r.p);
  const native=normalizedNative(r);
  const full=baseline[j].supported?baseline[j].curve:null;
  const plain={scale:[1,1],amp:[.6,.6],horizon:[0,0]};
  const praw=grazingAt(r.p,plain,r.phases);
  const newDepth=model?grazingAt(r.p,model.coeff,r.phases).depth:null;
  const branch=r.phases.map(t=>Math.abs(wrap(t))<.25?0:1);
  const getDepth=(d,k)=>max(d.filter((_,i)=>branch[i]===k));
  const truthLoss=r.horizon.map((h,i)=>Math.max(0,h-r.flux[i]));
  const td=[0,1].map(k=>getDepth(truthLoss,k));
  const md=newDepth?[0,1].map(k=>getDepth(newDepth,k)):null;
  const pd=[0,1].map(k=>getDepth(praw.depth,k));
  const err=curve=>curve?.phases?curve.phases.length?
    native.map((v,i)=>interpolate(curve.phases,curve.model,r.phases[i])-v):null:null;
  const delta=err(model),old=err(full),live=err(routed?.[j]?.curve);
  out.push({id:r.id,anchor:r.anchor,mode,inclination:r.p.inclination,
    nominal:r.nominal_overlap,td,md,pd,newRms:delta&&rms(delta),newPeak:delta&&max(delta.map(Math.abs)),
    oldRms:old&&rms(old),oldPeak:old&&max(old.map(Math.abs)),
    ...(live?{routedRms:rms(live),routedPeak:max(live.map(Math.abs)),routedGrazing:routed[j].kind==='grazing eclipse'}:{})});
}
function summary(rows){
  const fitted=rows.filter(x=>x.md), anchors=new Set(fitted.map(r=>r.anchor));
  const depths=fitted.flatMap(r=>r.td.map((t,i)=>({t,p:r.md[i],plain:r.pd[i]})));
  const measurable=depths.filter(r=>r.t>=.0006);
  const absence=depths.filter(r=>r.t<=.00010);
  const pass=(p,t)=>Math.abs(p-t)<=Math.max(.00030,.1*t);
  const amp=measurable.length?measurable.filter(r=>pass(r.p,r.t)).length/measurable.length:null;
  const plain=measurable.length?measurable.filter(r=>pass(r.plain,r.t)).length/measurable.length:null;
  const falseDip=absence.filter(r=>r.p>.00030).length;
  const compare=fitted.filter(r=>r.oldRms!==null);
  const s={attempted:rows.length,answered:fitted.length,anchors:anchors.size,measurable:measurable.length,
    depthPass:amp,plainDepthPass:plain,absences:absence.length,falseDip,added:fitted.filter(r=>r.oldRms===null).length,
    rmsP95:quantile(fitted.map(r=>r.newRms),.95),peakP95:quantile(fitted.map(r=>r.newPeak),.95),
    common:compare.length,commonOldRms:compare.length?rms(compare.map(r=>r.oldRms)):null,commonNewRms:compare.length?rms(compare.map(r=>r.newRms)):null};
  const curvesByAnchor=new Map();
  for (const r of fitted) {
    if(!curvesByAnchor.has(r.anchor))curvesByAnchor.set(r.anchor,[]);
    curvesByAnchor.get(r.anchor).push(r);
  }
  s.reversedFades=0;
  for(const arr of curvesByAnchor.values()) {
    arr.sort((a,b)=>a.inclination-b.inclination);
    for(let i=1;i<arr.length;i++)for(let k=0;k<2;k++)
      if(arr[i].md[k]<arr[i-1].md[k]-1e-10)s.reversedFades++;
  }
  if(routed){
    const live=rows.filter(x=>x.routedGrazing);
    s.routedCount=live.length;
    s.routedRmsP95=quantile(live.map(r=>r.routedRms),.95);
    s.routedPeakP95=quantile(live.map(r=>r.routedPeak),.95);
    s.routedRegressions=live.filter(r=>r.oldRms!==null&&r.routedRms>r.oldRms+1e-5).length;
  }
  s.accepted=s.anchors>=2&&s.answered>=8&&s.measurable>=6&&s.absences>=4&&s.falseDip===0&&s.reversedFades===0&&
    s.depthPass>=.8&&s.rmsP95<=.001&&s.peakP95<=.004;
  return s;
}
const results=Object.fromEntries([...new Set(out.map(r=>r.mode))].map(m=>[m,summary(out.filter(r=>r.mode===m))]));
fs.writeFileSync(reportFile,JSON.stringify({modes:results,validation:out},null,2)+'\n');
console.log(JSON.stringify(results,null,2));

// Exercise the existing application router with the exact released predictor artifacts, excluding dataset-specific historical fits.
import {makeCabbageRangePredictor} from '../../site/experiment/cabbage-range-predict.mjs';
import fs from 'node:fs';
import {makeGrazingPredictor} from '../../site/experiment/grazing-predict.mjs';
import {createHash} from 'node:crypto';
import vm from 'node:vm';
import {gunzipSync} from 'node:zlib';
import {makeObservedRangePredictor} from '../../site/experiment/observed-range-predict.mjs';
import {makePredictor} from '../../site/experiment/predict.mjs';
import {makeJointPredictor} from '../../site/experiment/joint_predict.mjs';
import {makeDiscModel} from '../../site/experiment/discs.mjs';
import {makeContactPredictor} from '../../site/experiment/contact-predict.mjs';
import {contactTemperaturePreview} from '../../site/experiment/contact-temperature-preview.mjs';
import {makeSemiPredictor} from '../../site/experiment/semi-predict.mjs';
import {makeLiteratureLocalPredictor} from '../../site/experiment/literature-local-predict.mjs';
import {makeKicSurfacePredictor} from '../../site/experiment/kic-surface-predict.mjs';
import {clearSeparation,supported as detachedWithin,makeRegionalPredictor} from '../../site/experiment/regional-surface.mjs';
import {makeEccentricLobePredictor,makeSurfacePredictor,makeTemperaturePredictor} from '../../site/experiment/surface_predict.mjs';
import {makeBroadPredictor} from '../../site/experiment/broad-predict.mjs';
import {makeNearPredictor} from '../../site/experiment/near-lobe.mjs';
import {heldPrimaryMass,holdMassPreview} from '../../site/experiment/mass-preview.mjs';
import {geometryPhysicalReason} from '../../site/experiment/preview-confidence.mjs';
const exp=name=>JSON.parse(fs.readFileSync(new URL('../../site/experiment/'+name+'.json',import.meta.url)));
const table=JSON.parse(fs.readFileSync(new URL('../../site/study/table.json',import.meta.url)));
const display=exp('display-model'), discModel=makeDiscModel(display.table,display.n,display.fixed);
const source=fs.readFileSync(new URL('../../site/assets/app.js',import.meta.url),'utf8');
const original=source.slice(source.indexOf('function clearUnheated('),source.indexOf('// Both lists are sorted'));
const state={dataset:{},fileDefaults:{},quality:'preview',parameters:{}};
const bounds={inclination:[0,90],radius_primary:[.015,.32],radius_secondary:[.015,.29],temperature_ratio:[.4,1.4],mass_ratio:[.14,1.5],eccentricity:[0,.50],omega:[0,360],period:[.1,100],primary_teff:[3500,25000],primary_mass:[.4,12],fillout_factor:[.05,.67]};
const ecc=exp('eccentric-lobe');
const ctx=vm.createContext({state,latestCompleted:null,geometryPhysicalReason,clearSeparation,detachedWithin,
 inSliderRanges:p=>Object.entries(bounds).every(([k,[a,b]])=>p[k]>=a&&p[k]<=b),
 compareDisplayCurve:(curve,obs,match=true)=>match?{}:{phases:curve.phases,model:curve.model}, normalizedData:()=>({}), temperatureFromCompleted:()=>null,
 contactTemperaturePreview,heldPrimaryMass,holdMassPreview,discModel,
 predictDisplay:makePredictor(display),paired:makePredictor(display),joint:makeJointPredictor(exp('joint')),
 predictObservedRange:makeObservedRangePredictor(JSON.parse(gunzipSync(fs.readFileSync(new URL('../../site/experiment/observed-range-model.json.gz',import.meta.url)))),table),
 predictKicSurface:makeKicSurfacePredictor(exp('kic-surface-model')),
 predictContact:makeContactPredictor(exp('contact-model')),predictContactRange:makeContactPredictor(exp('contact-range-model')),
 predictSemi:makeSemiPredictor(exp('semi-model')),predictLiteratureLocal:makeLiteratureLocalPredictor(exp('literature-local-model')),
 predictRegional:makeRegionalPredictor({regions:[...exp('regional-model').regions,...exp('non-eclipsing-tides').regions]},table),
 predictBroad:makeBroadPredictor(exp('broad-model'),table),predictNear:makeNearPredictor(exp('near-lobe-model'),table),
 predictSurface:makeSurfacePredictor(exp('surface'),discModel),predictTemperature:makeTemperaturePredictor(exp('temperature-tides')),
 predictEccentricSweep:makeEccentricLobePredictor(ecc),eccentricSweepSpec:ecc,nearRocheReference:exp('near-roche-reference'),
 predictPrimaryTemperature:null,
 predictGrazing:process.argv.includes('--grazing')?makeGrazingPredictor(exp('grazing-calibration')):null,
 predictLongContact:process.argv.includes('--long-contact')?makeCabbageRangePredictor(exp('long-contact-blackbody')):null,
 predictBlackbodyRange:process.argv.includes('--blackbody')?makeCabbageRangePredictor(exp('broad-blackbody-preview')):null,
 predictPrimaryDonor:makeCabbageRangePredictor(exp('primary-donor-neighborhood')),
 predictCatalogRange:makeCabbageRangePredictor(JSON.parse(gunzipSync(fs.readFileSync(new URL('../../site/experiment/cabbage-range-model.json.gz',import.meta.url))))),
});
vm.runInContext(original,ctx);
const rows=JSON.parse(fs.readFileSync(0,'utf8'));
const res=[];
for(const row of rows){
 const p=row.p;state.parameters=p;state.fileDefaults=p;
 const blocking=Object.entries(bounds).filter(([k,[a,b]])=>p[k]<a||p[k]>b)
   .map(([k])=>k).filter(k=>!(p.contact&&k.startsWith('radius_'))&&!(p.semidetached&&k==='radius_secondary'));
 const physical=geometryPhysicalReason(p);
 const curve=physical?null:ctx.approximateView();
 res.push({id:row.id,physical,blocking,supported:!physical&&!blocking.length&&!!curve?.model&&!curve?.omitted?.length&&!curve?.primaryMassHeld,digest:curve?.model?createHash('sha256').update(JSON.stringify(curve.model)).digest('hex'):null,blackbody:!!curve?.blackbodyGuide,kind:curve?.surfaceMode??(curve?.flatSphere?'flat':curve?.model?'other':null),
   tier:curve?.previewConfidence??null,omitted:curve?.omitted??[],...(process.argv.includes('--curves')&&curve?{curve}:{})});
}
console.log(JSON.stringify(res));

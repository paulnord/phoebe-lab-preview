import {meshAdvice,nativeTarget,nativeTargets} from './mesh-guidance.mjs';
import {withObservedStarter} from './observed-starters.mjs';
import {integrateCurve} from './cadence.mjs';
import {ou5Previews,compareOu5} from './ou5-preview.mjs';
import {family as previewFamily} from '../experiment/classic-multiband/predict.mjs';
import {methodsFor} from '../experiment/classic-multiband/availability.mjs';
import {previewDownload, previewIndicator} from './preview-download.mjs';
import {multibandPreview} from './multiband-preview.mjs';
import {CLASSIC_BANDS,MODEL_BANDS,OU5_BANDS,ou5Band,bandLabel,compareBandLabels,observedBand,observedLabel,modelBand,bandSupported,bandMismatch,pairedBandPreset} from './passband.mjs?v=026-picker-polish';
import {bindExamplesPicker,filterExamples,preloadFilterExamples} from './examples-picker.mjs?v=026-picker-polish';
import {bindWorkbenchPanes} from './workbench-panes.mjs?v=four-button-toolbar1';
import {phasePlotPadding,phaseStart,phaseTicks,phaseLabel,displayedPhase,tracePhaseCurve} from './phase-display.mjs';
import {makePrimaryTemperaturePredictor,temperatureFromCompleted} from '../experiment/primary-temperature-predict.mjs?v=teff1';
import {contactTemperaturePreview} from '../experiment/contact-temperature-preview.mjs?v=contact-teff1';
import {makeSemiRadiusPredictor,sessionRadiusCalibration,wideOrdinaryRadius} from '../experiment/semi-radius.mjs';
import {heldPrimaryMass,holdMassPreview} from '../experiment/mass-preview.mjs?v=mass-hold1';
import {fileDefaults,modelMode,switchModelGeometry} from './model-defaults.mjs?v=survey3';
import {bindOrbitViewer,surfaceGeometryKey,snapshotOrbitViews} from './orbit-viewer.mjs?v=surface-temperature-scale1';
import {bindSolveOrbit,bindStarGuide} from './stellar-shapes.mjs?v=camera-detail1';
import {clearSeparation, supported as detachedWithin} from '../experiment/regional-surface.mjs?v=8d3e42c13d757728';
import {bindVelocityPlot,parseVelocity,validateVelocity} from './radial-velocity.mjs?v=rv-gamma';
import {bindNativeFiles} from './native-files.js?v=3b11b7a04ffb63a2';
import {requestMatches} from './request-guard.mjs?v=geometry1';
import {createScientificEngine,nativeKernelConfig,nativeKernelRequired} from './engine-client.mjs?v=colab-native2';
import {applyBrowserWorkerDefaults,applyColabRuntimeUI,applyColabWorkerStatus,canOpenAdvancedWorkspace,isNativeProjectJson,NATIVE_PROJECT_ERROR} from './runtime-mode.mjs?v=instant-preview-guide1';
import {geometryPhysicalReason,geometryPhysicalIssue,freeLobeRadius} from '../experiment/preview-confidence.mjs?v=semi-radius1';
import {OBSERVATION_EXAMPLES,observationDataset} from './observation-examples.mjs?v=025-observed-1';
import {parameterExport,parameterTable,parameterTsv,parameterErrorLabel,scientificFigurePdf,scientificFigureSvg} from './scientific-export.mjs?v=fit-report-errors';
import {bindPrintReport} from './print-report.mjs?v=rv-gamma';
import {orbitSummary} from './orbit-summary.mjs';
import {bindJointFit,lightSettings,renderFitSummary} from './joint-fit.mjs?v=rv-gamma';
import {bindFittedSeriesViewer} from './joint-series-view.mjs?v=027';
const $ = (id) => document.getElementById(id);
const colabNativeMode=nativeKernelRequired;
if (colabNativeMode) {
  const label = document.querySelector('.model-toolbar .eyebrow');
  if (label) label.textContent = 'DEV 0.2.7 · 21 FILTERS';
}
import {hotPreview} from './hot-local-preview.mjs';
import {jointHotEnabled, loadHotWidePreview, supportKey} from '../experiment/hot-wide/preview.mjs';
const isHot=p=>['blackbody','tmap_sdO'].includes(p?.hot_atmosphere);
const hotLimits={primary_teff:[40000,140000],primary_mass:[.10,12],temperature_ratio:[.02,1.40],mass_ratio:[.03,1.50]};
const hotRadiusMax={radius_primary:.45,radius_secondary:.33};
const hotSettingKeys=[...Object.keys(hotLimits),...Object.keys(hotRadiusMax),'hot_efficiency','hot_loghefrac'];
const captureHotSettings=p=>Object.fromEntries(hotSettingKeys.map(key=>[key,p[key]]));
let hotSettingsSnapshot=null, standardStellarSettings=null;
function switchPrimaryAtmosphere(parameters,value,snapshot,controls) {
  const p={...parameters};
  if(value==='standard'){
    if(isHot(p))snapshot=captureHotSettings(p);
    if(standardStellarSettings)Object.assign(p,standardStellarSettings);
    for(const [key,{min,max}] of controls)if(hotLimits[key]&&(p[key]<min||p[key]>max))p[key]=DEFAULTS[key];
    if(p.radius_primary>.32)p.radius_primary=DEFAULTS.radius_primary;
    if(p.radius_secondary>.29)p.radius_secondary=DEFAULTS.radius_secondary;
    delete p.hot_atmosphere;delete p.hot_efficiency;delete p.hot_loghefrac;
  }else{
    if(!isHot(p)){
      standardStellarSettings=Object.fromEntries([...Object.keys(hotLimits),...Object.keys(hotRadiusMax)].map(key=>[key,p[key]]));
      if(snapshot)Object.assign(p,snapshot);
    }
    p.hot_atmosphere=value;
    p.primary_teff=Math.max(40000,Math.min(140000,p.primary_teff));
    p.hot_efficiency??=1;p.hot_loghefrac??=-.97;
  }
  return {parameters:p,snapshot};
}
const isRadius=key=>key==='radius_primary'||key==='radius_secondary';
const limitsFor=(key,min,max,p)=>isHot(p) ? hotLimits[key] ?? [min,hotRadiusMax[key]??max]
  : [min,p.semidetached&&isRadius(key) ? .50 : max];
if(!applyColabRuntimeUI(document,colabNativeMode))
  applyBrowserWorkerDefaults(document,navigator.hardwareConcurrency);
let jointFit;
const DEFAULTS = {primary_mass:1.2,primary_teff:6300,contact:false,semidetached:false,donor:'primary',inclination:84.5,radius_primary:.21,radius_secondary:.17,fillout_factor:.25,temperature_ratio:.84,mass_ratio:.75,eccentricity:0,omega:90,period:1.8,epoch:0,distortion:false,irradiation:false};
const KIC_TUNED = {inclination:87.9,radius_primary:.168,radius_secondary:.146,
  eccentricity:.268,omega:329,temperature_ratio:.935,mass_ratio:.84,
  primary_mass:1.89,primary_teff:6300,distortion:true,irradiation:true};
const GROUPS = [
  {name:'Orbit & timing',items:[
    ['period','Orbital period',.1,100,.01,7,'d','Use the arrow keys on a zoomed slider to step by 0.0000001 day.'],
    ['epoch','Primary-eclipse epoch',-1e9,1e9,.001,7,'d','Time of phase zero, in the same time system as your observations.'],
    ['inclination','Inclination',0,90,.1,1,'°','0° is face-on. At 90° the orbit is edge-on.'],
    ['eccentricity','Eccentricity',0,.50,.001,4,'','Zero is a circular orbit. Increasing eccentricity brings the stars closer together at periastron.'],
    ['omega','Periastron angle',0,360,1,0,'°','The orientation of an eccentric orbit.'],
  ]},
  {name:'Size & shape',items:[
    ['radius_primary','Primary radius / separation',.015,.32,.002,3,'','Larger stars generally make broader eclipses.'],
    ['radius_secondary','Secondary radius / separation',.015,.29,.002,3,'','Compare the eclipse widths and depths.'],
    ['fillout_factor','Contact fill-out factor',.05,.67,.005,3,'','Sets the shared Roche-envelope potential in contact mode.'],
  ]},
  {name:'Mass & temperature',items:[
    ['primary_mass','Primary mass',.4,12,.01,2,'M☉','Enter a measured mass if available. Also sets the radial-velocity scale.'],
    ['mass_ratio','Mass ratio M₂ / M₁',.14,1.5,.01,2,'','At fixed fractional radii, changing mass ratio mainly shifts surface gravity in the spherical preview.'],
    ['primary_teff','Primary temperature',3500,25000,10,0,'K','Changes both stars at fixed T₂/T₁. Tested examples have wider temperature previews; other systems can show a rough red preview after an exact run.'],
    ['temperature_ratio','Temperature ratio T₂ / T₁',.40,1.40,.005,3,'','Watch the relative depths of the two eclipses.'],
  ]},
];
const state = {parameters:{...DEFAULTS},quality:'preview',dataset:null,fileDefaults:null,result:null,revision:0,ready:false,busy:false,fitting:false,queued:false,worker:null,request:0,current:null};
let computeTimer,engineRestartTimer,toastTimer,parsedFile,exampleRequest=0;
const parameterInputs = new Map();
let predictGrazing = null;
let ordinaryPredictor = null, predictSemiRadius = null, atmosphereRefusalRevision = -1;
let sessionRadiusSpec=null, predictSessionRadius=null;
let hotPreviewSpecs=[];
let hotWidePreview=null;
const classicDownloads=new Map();
let previewDeclinedRevision=-1;
const hotNativeHistory=new Map();
let g2837PreviewPreset=null,exampleCatalogReady=false;
const selectedBand=()=>modelBand(state.dataset,state.parameters);
const twoBlackbodies=()=>pairedBandPreset(state.dataset)&&state.parameters.companion_atmosphere!=='ck2004';
const isK2=()=>state.dataset?.atlas_id==='th315' && state.dataset.model_disabled && /K2/.test(state.dataset.name);
const cadenceLabel=()=>ou5Band(state.dataset)?' · individual exposure times':state.dataset?.exposure_seconds?' · residuals use per-row exposures; displayed curve is instantaneous':state.dataset?.integration_seconds?' · '+(state.dataset.integration_seconds/60).toFixed(1)+' min average':'';
// The 0.2.6 filter scorecard selects Direct in every band. Retain a validated
// fallback where availability explicitly excludes it.
const previewMethod=()=>{
  const available=methodsFor(selectedBand(),previewFamily(state.parameters));
  return available.includes('direct')?'direct':available[0];
};
const canPreviewBand=()=>colabNativeMode && !ou5Band(state.dataset) && CLASSIC_BANDS.includes(selectedBand()) &&
  !twoBlackbodies() && !examplesOnly() && !!previewMethod();
const usesMultiband=()=>canPreviewBand() && (selectedBand()!=='Johnson:V' || previewMethod()==='direct');
const indicator=previewIndicator($('preview-download'),()=>{
  if(!colabNativeMode || !state.dataset || examplesOnly())return null;
  const band=bandLabel(selectedBand());
  let reason;
  if(nativeFailureRevision===state.revision || atmosphereRefusalRevision===state.revision){
    reason='Native calculation failed · '+band;
  }else if(previewDeclinedRevision===state.revision){
    reason=usesMultiband() && multiband.canTryDirect() && !unphysicalReason() ?
      multiband.reason() : 'Native PHOEBE only · '+band;
  }
  return {band,reason};
});
const multiband=multibandPreview(previewChoiceChanged,indicator.update);
const ou5Samples=ou5Previews(band=>{
  if(ou5Band(state.dataset) && selectedBand()===band)previewChoiceChanged();
},indicator.update);

const matchesCurrentBand=r=>r && (r.passband??'Johnson:V')===selectedBand();
const cadenceMatches=r=>ou5Band(state.dataset)
  ? r.integration_method==='per_exposure_gauss_legendre' && r.comparison?.exposure_seconds?.length===state.dataset.x.length
  : state.dataset?.exposure_seconds
    ? r.instantaneous_display===true
    : (r.integration_seconds??0)===(state.dataset?.integration_seconds??0);
let nativeFailureRevision=-1;
const observationsOnly=()=>!!(state.dataset?.model_disabled || state.dataset?.native_preview_blocked);
const modelBandUnchosen=()=>!!state.dataset?.observed_passband && !state.parameters.model_passband &&
  (!MODEL_BANDS.includes(state.dataset.observed_passband) || (!colabNativeMode && state.dataset.observed_passband!=='Johnson:V'));
const bandUnavailable=()=>modelBandUnchosen()||!bandSupported(selectedBand(),state.parameters,colabNativeMode,state.dataset);
const examplesOnly=()=>!!state.dataset && (observationsOnly() || bandUnavailable() ||
  (!state.parameters.model_passband && !pairedBandPreset(state.dataset) && isHot(state.parameters) &&
   (state.dataset.atlas_id==='hen2155' || state.dataset.native_passband!=='Johnson:V')));
const fitBandMismatch=()=>bandMismatch(state.dataset,state.parameters) &&
  (!!state.dataset?.observed_passband || selectedBand()!=='Johnson:V');
function bandDescription(){
  if(!state.dataset)return '';
  const obs=observedBand(state.dataset), model=selectedBand();
  const lead='Observed: '+(obs?observedLabel(state.dataset):'filter not specified');
  if(isK2())return lead+' · Observations only · K2 exposure and dilution are unmodeled.';
  if(examplesOnly())return lead+' · No live model'+(bandUnavailable() && !observationsOnly()?' in '+bandLabel(model):'');
  const annotation=state.dataset.comparison_passband===model?' (approximation)':
    bandMismatch(state.dataset,state.parameters)?' (different filter)':'';
  return lead+' · Model: '+bandLabel(model)+annotation+cadenceLabel();
}
function updateBandControls(){
  const select=$('model-passband'), band=selectedBand(), obs=observedBand(state.dataset), p=state.parameters;
  const wfc=ou5Band(state.dataset);
  for(const option of select.querySelectorAll('[data-wfc]'))if(!wfc)option.remove();
  if(wfc)for(const name of OU5_BANDS){
    if(MODEL_BANDS.includes(name) || [...select.options].some(o=>o.value===name))continue;
    const option=new Option(bandLabel(name),name);
    option.dataset.wfc='true';
    select.add(option,[...select.options].find(o=>compareBandLabels(name,o.value)<0)??null);
  }
  select.value=(modelBandUnchosen()||observationsOnly())?'':band;
  $('companion-controls').hidden=!colabNativeMode || !pairedBandPreset(state.dataset);
  $('companion-atmosphere').disabled=state.fitting;
  $('companion-atmosphere').value=p.companion_atmosphere??'blackbody';
  $('companion-help').textContent=twoBlackbodies()?'Original preset. CK2004 changes the companion and enables experimental previews.':
    state.dataset?.atlas_id==='th315'?'CK2004 coverage excludes this preset’s initial secondary.':'Using the companion atmosphere from the preview training set.';
  select.disabled=!colabNativeMode||!state.dataset||observationsOnly()||state.fitting;
  for(const option of select.options)option.disabled=option.value!==band && !bandSupported(option.value,p,colabNativeMode,state.dataset);
  $('observed-passband-label').textContent='Observed: '+(obs?observedLabel(state.dataset):'filter not specified');
  $('passband-help').textContent=nativeFailureRevision===state.revision?'Native '+bandLabel(band)+' unavailable for these settings.':isK2()?'Observations only. No aperture dilution or K2 exposure model.':observationsOnly()?'This example has no live model.':
    modelBandUnchosen()?'No matched model for this filter. Choose a comparison band explicitly.':
    bandUnavailable()?(!colabNativeMode?'Open the native Colab notebook for this filter.':'Native model unavailable for this filter.'):
    twoBlackbodies()?'Two blackbodies · native only · preview unavailable.':
    !colabNativeMode?'Open the native Colab notebook for more filters.':
    wfc?(bandMismatch(state.dataset,p)?
      'Different filters · shape only. Preview inclination from 79.1° to 85.1° at the preset settings.':
      'Ou 5 · experimental preview from 77.1° to 87.1°. Release for native PHOEBE with individual exposures. Use the native result for eclipse timing, width and depth.'):
    state.dataset?.comparison_passband===band?'Approximate filter · compare shapes only.':
    bandMismatch(state.dataset,p)?'Different filters · compare shapes only.':
    !previewMethod()?'Native PHOEBE only for this geometry and atmosphere. Release the slider to calculate the curve.':
    state.dataset?.integration_seconds?'Model averaged over the observation cadence.':
    band==='Kepler:mean'?'Instantaneous Kepler response. Exposure and dilution are unmodeled.':'Native PHOEBE runs in the selected band.';
  indicator.update();
  const line=$('passband-comparison');
  line.textContent=bandDescription();line.hidden=!state.dataset;
}
let predictLongContact = null, predictBlackbodyRange = null, predictPrimaryDonor = null, predictCatalogRange = null, predictObservedRange = null, predictKicSurface = null, predictPrimaryTemperature = null;
let predictEccentricSweep = null, eccentricSweepSpec = null;
let predictNear = null, nearRocheReference = null, predictBroad = null, predictTemperature = null, predictSurface = null, predictRegional = null, predictDisplay = null, predictContact = null, predictContactRange = null, predictSemi = null, predictLiteratureLocal = null, dragView = null, pointerHeld = false;
const modeOf=modelMode;
const modeSnapshots={detached:null,semi:null,contact:null};
let timingRevision=-1, liveTiming=null;
let exactPartial = null, previousExact = null, engineFailed = false, elapsedTimer;
let orbitDetail='high',orbitSurface={key:null,geometryKey:null,detail:'high',displayDetail:null,status:'idle',mesh:null,error:null,id:null},surfaceRequest=0,surfaceTimer;
let drawOrbitViewer=()=>{};
const exactHistory = new Map();
const modelHistory=[];
let historyIndex=-1;

function updateHistoryButtons() {
  const locked=state.fitting || pointerHeld;
  $('undo-model').disabled=locked || historyIndex<=0;
  $('redo-model').disabled=locked || historyIndex<0 || historyIndex===modelHistory.length-1;
}

function recordModel() {
  const previous=modelHistory[historyIndex];
  const rv=activeVelocity(state.dataset), gamma=displayGamma(rv);
  const priorGamma=previous && previous.rv===rv ? previous.gamma : rv?.gamma??0;
  if(!previous || gamma!==priorGamma || [...Object.keys(DEFAULTS),'hot_atmosphere','hot_efficiency','hot_loghefrac','model_passband','companion_atmosphere'].some(key=>previous.parameters[key]!==state.parameters[key])) {
    modelHistory.splice(historyIndex+1);
    modelHistory.push({parameters:{...state.parameters},rv,gamma});
    if(modelHistory.length>101) modelHistory.shift();
    historyIndex=modelHistory.length-1;
  }
  updateHistoryButtons();
}

function stepModel(direction) {
  const target=historyIndex+direction;
  if(state.fitting || pointerHeld || target<0 || target>=modelHistory.length) return;
  const before=state.parameters;
  const snapshot=modelHistory[target], rv=activeVelocity(state.dataset);
  historyIndex=target;
  state.parameters={...snapshot.parameters};
  if(rv)velocityOffsets.set(rv,snapshot.rv===rv ? snapshot.gamma : rv.gamma??0);
  if(Object.keys({...before,...state.parameters}).every(key=>before[key]===state.parameters[key])){
    drawVelocityPlot(state.parameters,state.dataset);
    updateHistoryButtons();
    return;
  }
  if(isHot(before)&&!isHot(state.parameters))hotSettingsSnapshot=captureHotSettings(before);
  const changed=Object.keys(DEFAULTS).filter(key=>before[key]!==state.parameters[key]);
  Object.keys(zoomOptions).forEach(centerSlider);
  updateControlValues();
  parametersChanged(false,true,changed.length===1 ? changed[0] : null);
}

let latestCompleted=null, latestFit=null, previousReference=null;
let currentCurveLabel='PHOEBE model';
const plotSettings={previous:true,signedLog:false,shiftedPhase:true,savedStarter:true};
try {
  const saved=JSON.parse(localStorage.getItem('phoebe.plot.settings')||'{}');
  for(const key of Object.keys(plotSettings)) if(typeof saved?.[key]==='boolean')plotSettings[key]=saved[key];
} catch { /* Use default visibility when browser storage is unavailable. */ }

const plotPhases=()=>isHot(state.parameters) || state.parameters.distortion || state.parameters.contact || state.parameters.semidetached ? Number($('tidal-phases').value) : 513;
const meshOverride=()=>ou5Band(state.dataset) ? null : Number($('light-mesh').value)||null;
const nativeMesh=()=>nativeTarget(state.parameters,state.quality,meshOverride());
const geometryKey=()=>JSON.stringify([state.quality,plotPhases(),meshOverride(),state.parameters.hot_atmosphere,state.parameters.hot_efficiency,state.parameters.hot_loghefrac,state.parameters.companion_atmosphere,selectedBand(),...Object.keys(DEFAULTS).map(k=>state.parameters[k])]);

function rememberExact(result) {
  latestCompleted=result;
  if(result.fit) latestFit=result;
  previousExact=result;
  if(result.fit || result.phases.length!==plotPhases())return;
  const key=geometryKey();
  exactHistory.delete(key);
  exactHistory.set(key,result);
  if(exactHistory.size>8)exactHistory.delete(exactHistory.keys().next().value);
}

function restoreExact() {
  const saved=exactHistory.get(geometryKey());
  if(!saved)return false;
  if(state.current)state.worker?.postMessage({type:'release',id:state.current.id});
  clearTimeout(computeTimer);state.queued=false;state.current=null;
  const preview=dragView || approximateView();
  clearDisplay();exactPartial=null;
  showAgreement(preview,saved,true);
  state.result={...saved,revision:state.revision};previousExact=state.result;latestCompleted=state.result;
  setBusy(false);updateExportButtons();
  $('plot-placeholder').hidden=true;
  status(`Exact PHOEBE · ${selectedBand()!=='Johnson:V'?saved.passband+' · ':''}${saved.phases.length} phases${saved.mesh_target?' · mesh '+saved.mesh_target.toLocaleString('en-US'):''} · restored`);drawPlots();updateStats();
  return true;
}

function currentExact(){return state.result?.revision===state.revision ? state.result : null;}
function updateExportButtons(){
  const exact=!!currentExact();
  $('export-button').disabled=!exact;
  $('figure-export-button').disabled=!exact;
  const fitResult=currentExact()?.fit;
  $('fit-result-button').hidden=!(fitResult&&(fitResult.joint||fitResult.uncertainty));
  $('rv-joint-guide-note').hidden=!(fitResult?.joint&&currentExact()?.radial_velocity?.length);
  $('parameter-export-button').disabled=!state.dataset||examplesOnly();
  $('parameter-summary-button').disabled=!state.dataset||examplesOnly();
}

function parameterRecord(){
  const result=currentExact();
  return parameterExport({parameters:{...state.parameters},dataset:state.dataset,result,
    quality:state.quality,nativePhases:plotPhases(),meshOverride:meshOverride(),
    runtime:colabNativeMode?'Colab native Python':'Browser WebAssembly'});
}

function downloadParameterRecord(){
  if(!state.dataset)return;
  download('phoebe-parameters.json',JSON.stringify(parameterRecord(),null,2));
}

function showParameterRecord(){
  if(!state.dataset)return;
  const report=parameterRecord(),body=$('parameter-table-body');body.replaceChildren();
  for(const row of parameterTable(report)){
    const tr=document.createElement('tr');
    for(const value of [row.parameter,row.value,row.unit,row.role,parameterErrorLabel(row)]){const td=document.createElement('td');td.textContent=value;tr.append(td);}
    body.append(tr);
  }
  $('parameter-authority').textContent=report.authority.statement;
  $('parameter-fit-note').textContent=report.fit?.note??'No current fit; no parameter errors are shown.';
  const warning=$('parameter-fit-warning');
  warning.hidden=!report.fit?.uncertainty_warning;
  warning.textContent=report.fit?.uncertainty_warning??'';
  $('parameter-copy-fallback').hidden=true;
  $('parameter-dialog').showModal();
}

function figureRequest(){
  const result=currentExact();if(!result)throw Error('Run an exact PHOEBE calculation before exporting a figure.');
  const [width,height]=$('figure-size').value.split('x').map(Number);
  const options={observations:$('figure-observations').checked,model:$('figure-model').checked,
    residuals:$('figure-residuals').checked,legend:$('figure-legend').checked};
  if(!options.observations&&!options.model)throw Error('Select observations or the exact curve.');
  return {datasetName:state.dataset?.name,result,width,height,options};
}

function showFigureExport(){
  if(!currentExact())return;
  $('figure-error').textContent='';$('figure-dialog').showModal();
}

async function svgPngBlob(svg,width,height,scale){
  const url=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'})),image=new Image();
  try{
    await new Promise((resolve,reject)=>{image.onload=resolve;image.onerror=()=>reject(Error('The browser could not render the PNG source.'));image.src=url;});
    const canvas=document.createElement('canvas');canvas.width=width*scale;canvas.height=height*scale;
    const context=canvas.getContext('2d');context.imageSmoothingEnabled=true;context.imageSmoothingQuality='high';
    context.drawImage(image,0,0,canvas.width,canvas.height);
    return await new Promise((resolve,reject)=>canvas.toBlob(blob=>blob?resolve(blob):reject(Error('The browser could not encode PNG output.')),'image/png'));
  }finally{URL.revokeObjectURL(url);}
}

async function copyWithFallback(text,label,fallbackText=text){
  try{await navigator.clipboard.writeText(text);$('parameter-copy-fallback').hidden=true;toast(`Copied ${label}.`);}
  catch{
    const box=$('parameter-copy-text');box.value=fallbackText;$('parameter-copy-fallback').hidden=false;box.focus();box.select();
    toast('Clipboard access was unavailable. The text is selected for manual copying.');
  }
}
const legend = document.querySelector('.chart-legend span:last-child');

function labelCurve(text) {
  currentCurveLabel=text;
  legend.lastChild.textContent = text;
  const swatch=legend.querySelector('i');
  const partial=exactPartial?.revision===state.revision;
  const faint=!!dragView && !partial;
  legend.hidden=!!savedStarter() || (!!state.dataset?.saved_starter && examplesOnly()) || text==='Previous-period PHOEBE curve' || (!dragView && !partial && text.startsWith('Previous PHOEBE curve'));
  const key=$('preview-overlay-key');
  key.hidden=!(dragView && partial);
  if (!key.hidden) {
    key.title=previewLabel();
    key.lastChild.textContent=dragView.multiband || dragView.hotWide || dragView.ordinaryPreview || dragView.ordinaryPartial || dragView.ordinaryAtmosphereRefused ? key.title :
      dragView.savedPreview ? 'Saved PHOEBE preview' : dragView.omitted?.length ? key.title : dragView.flatSphere ? 'Spherical preview' :
      dragView.surfaceMode ? 'Preview · '+dragView.surfaceMode : 'Preview';
    const previewSwatch=key.querySelector('i');
    previewSwatch.style.backgroundColor=previewColor(dragView);
    previewSwatch.style.opacity='.36';
    previewSwatch.style.height='7px';
  }
  swatch.style.backgroundColor=faint ? previewColor(dragView) : '';
  swatch.style.height=faint ? '8px' : '';
  swatch.style.opacity=faint ? '.36' : '';
  swatch.style.filter=faint ? 'blur(1.8px)' : '';
}
function clearDisplay() {
  $('preview-agreement').hidden=true;
  dragView = null;
  labelCurve('PHOEBE model');
}

function clearUnheated(p) {
  return !p.contact && !p.semidetached && p.irradiation === false && inSliderRanges(p) && detachedWithin(p,{}) &&
    clearSeparation(p,p.distortion ? 1.2 : 1);
}

function nearTidalLimit(p) {
  return !p.contact && !p.semidetached && p.distortion && !detachedWithin(p,{},.85);
}
function secondaryOverflows(p) {
  const spec=eccentricSweepSpec;
  return spec && p.eccentricity>=spec.secondaryLimit &&
    ['mass_ratio','radius_primary','radius_secondary'].every(key=>p[key]===spec.fixed[key]);
}
function nearLimitLabel(p) {
  return secondaryOverflows(p)?'Secondary fills its Roche lobe at periastron':'Near Roche limit · waiting for PHOEBE';
}
const unphysicalReason=(p=state.parameters)=>geometryPhysicalReason(p);
const previewTier=curve=>curve?.previewConfidence || (curve?.exploratory?'caution':'good');
const previewColor=curve=>({good:'#248a5a',caution:'#c39b0b',outside:'#c43d3d'})[previewTier(curve)]||'#c39b0b';
const withConfidence=curve=>curve ? {...curve,previewConfidence:previewTier(curve)} : null;
const syntheticV={synthetic:true,atlas_id:'synthetic-panel',native_passband:'Johnson:V'};
function approximateView() {
  const curve=computePreview();
  previewDeclinedRevision=curve ? -1 : state.revision;
  indicator.update();
  return curve;
}

function computePreview() {
  if(!state.dataset || examplesOnly() || twoBlackbodies())return null;
  const band=selectedBand(), p=state.parameters;
  if(ou5Band(state.dataset)){
    if(!colabNativeMode || nativeFailureRevision===state.revision || atmosphereRefusalRevision===state.revision)return null;
    return compareOu5(ou5Samples.curve(state.dataset,p,band),normalizedData(),p.period);
  }
  if(!usesMultiband()){
    if(band!=='Johnson:V')return null;
    const base=classicView(p,state.dataset);
    if(!base || !state.dataset.integration_seconds)return base;
    const averaged=integrateCurve(base,state.dataset.integration_seconds,p.period);
    return averaged ? {...averaged,...compareDisplayCurve(averaged,normalizedData())} : null;
  }
  if(unphysicalReason(p) || atmosphereRefusalRevision===state.revision)return null;
  const raw=multiband.curve(p,band,previewMethod(),controls=>
    classicView({...controls,model_passband:'Johnson:V'},syntheticV,true));
  const curve=integrateCurve(raw,state.dataset.integration_seconds,p.period);
  return curve ? {...curve,...compareDisplayCurve(curve,normalizedData())} : null;
}

function classicView(p, dataset, baseline=false) {
  // The correction was fitted to cold-start, observation-independent Classic V.
  // All display scaling happens after adding the passband difference.
  const display=baseline ? curve=>curve :
    (curve,scale=true)=>compareDisplayCurve(curve,normalizedData(),scale);
  if(isHot(p))return shippedApproximateView(p,dataset,baseline,display);
  let shipped;
  try {
    shipped=shippedApproximateView(p,dataset,baseline,display);
  } catch (error) {
    // The released disc interpolation can decline a temperature or gravity. Native compute still runs.
    if (error.message!=='Outside the atmosphere table') throw error;
    shipped=null;
  }
  if (unphysicalReason(p)) return null;
  const ordinaryDomain=inSliderRanges(p) || (wideOrdinaryRadius(p) && (dataset.native_passband??'Johnson:V')==='Johnson:V');
  const learned=!shipped?.semiRadius && ordinaryPredictor && ordinaryDomain ? ordinaryPredictor(p,shipped) : null;
  let curve=learned ? {...learned,...display(learned)} : shipped;
  if (!curve) return null;
  if (curve.omitted?.length || curve.primaryMassHeld) {
    curve={...curve,ordinaryPartial:true,previewConfidence:'outside'};
  }
  if (!baseline && atmosphereRefusalRevision===state.revision) {
    curve={...curve,ordinaryAtmosphereRefused:true,previewConfidence:'outside'};
  }
  return curve;
}
function shippedApproximateView(p,dataset,baseline,display) {
  if(isHot(p)){
    if(unphysicalReason(p))return null;
    const hashes=globalThis.PHOEBE_COLAB_NATIVE?.table_sha256;
    const key=supportKey(dataset,p);
    const native=baseline ? undefined : hotNativeHistory.get(key);
    if((!baseline && atmosphereRefusalRevision===state.revision) || native===false ||
       (hotWidePreview?.matchesTables(hashes) && hotWidePreview.refused(key)))return null;
    const predictWide=()=>hotWidePreview?.predict(dataset,p,hashes,key,native);
    const approximate=jointHotEnabled() ? predictWide() :
      hotPreview(hotPreviewSpecs,dataset,p,hashes) ?? predictWide();
    return approximate ? {...approximate,...display(approximate),omitted:[]} : null;
  }
  const grazing=dataset && inSliderRanges(p) && predictGrazing?.(p);
  const existing=existingApproximateView(p,dataset,baseline,display);
  const wellFormed=c=>c && !c.omitted?.length && !c.primaryMassHeld;
  const old=wellFormed(existing)||!dataset ? existing : (
    predictPrimaryDonor?.(p) ?? predictCatalogRange?.(p) ?? predictBlackbodyRange?.(p) ?? predictLongContact?.(p)
  );
  if(grazing) {
    const guided={...grazing,...display(grazing),omitted:[]};
    if(!wellFormed(old)||grazing.edgeWeight>=1) return guided;
    // Fade to a prior preview at the edge of the trained band instead
    // of replacing it abruptly. Both inputs use the same scaling convention.
    const previous=old===existing?old:{...old,...display(old),omitted:[]};
    if(grazing.edgeWeight<=0) return previous;
    const grid=[...new Set([...guided.phases,...previous.phases])].sort((a,b)=>a-b);
    const along=(curve,p)=>{
      const x=curve.phases,y=curve.model;
      let j=0;
      return p.map(t=>{
        while(j<x.length-2&&x[j+1]<t)j++;
        const w=Math.max(0,Math.min(1,(t-x[j])/(x[j+1]-x[j])));
        return y[j]+w*(y[j+1]-y[j]);
      });
    };
    const before=along(previous,grid),after=along(guided,grid);
    const model=before.map((v,j)=>v+grazing.edgeWeight*(after[j]-v));
    return {...guided,...display({phases:grid,model},false)};
  }
  if(old===existing)return old;
  return old ? {...old,...display(old),omitted:[]} : existing;
}
function existingApproximateView(p,dataset,baseline,display) {
  if(unphysicalReason(p))return null;
  const isKic=dataset?.provenance?.paper==='https://doi.org/10.1093/mnras/stt886';
  const finish=curve=>({...curve,...display(curve),omitted:[]});
  const sessionRadius=!baseline && dataset && predictSessionRadius?.(p,dataset.native_passband);
  if(sessionRadius)return finish({...sessionRadius,sessionRadius:true});
  const radius=dataset && predictSemiRadius?.(p,dataset.native_passband);
  if(radius)return finish(radius);
  const temperature=p.primary_teff!==(baseline ? DEFAULTS.primary_teff : state.fileDefaults?.primary_teff);
  const localKic=dataset && predictKicSurface?.(p);
  if(localKic)return finish(localKic);
  const grid=dataset && temperature && predictPrimaryTemperature?.(p);
  if(grid)return finish(grid);
  const kic=isKic && predictKicSurface?.(p,true);
  if(kic)return finish(kic);
  const referenceScale=p.primary_mass===1.2 && p.primary_teff===6300;
  if(!referenceScale){
    if(!dataset)return null;
    const curve=predictObservedRange?.(p);
    if(curve)return {...curve,...display(curve),omitted:[]};
    const contactSketch=contactTemperaturePreview(p,q=>predictObservedRange?.(q)
        ?? predictContactRange?.(q) ?? predictContact?.(q));
    if(contactSketch)return finish(contactSketch);
    const sketch=!baseline && temperature && matchesCurrentBand(latestCompleted) && temperatureFromCompleted(p,latestCompleted);
    if(sketch)return finish(sketch);
    const mass=heldPrimaryMass(p);
    const held=mass===null ? null : holdMassPreview(predictObservedRange?.({...p,primary_mass:mass}),mass);
    return held ? {...held,...display(held),omitted:[]} : null;
  }
  if(p.contact){
    if(!dataset)return null;
    const previewParameters={...p,epoch:0};
    const old=predictLiteratureLocal?.(previewParameters) ?? predictContact?.(previewParameters) ?? predictContactRange?.(previewParameters);
    const curve=old&&old.previewConfidence!=='outside' ? old : predictObservedRange?.(previewParameters) ?? old;
    return curve ? {...curve,...display(curve),omitted:[]} : null;
  }
  if(p.semidetached){
    if(!dataset)return null;
    const previewParameters={...p,epoch:0};
    const old=predictLiteratureLocal?.(previewParameters) ?? predictSemi?.(previewParameters);
    const curve=old&&old.previewConfidence!=='outside' ? old : predictObservedRange?.(previewParameters) ?? old;
    return curve ? {...curve,...display(curve),omitted:[]} : null;
  }
  const omitted=[p.distortion && 'tides',p.irradiation && 'heating'].filter(Boolean);
  if (!dataset || !predictDisplay || secondaryOverflows(p)) return null;
  const smallRadius=p.radius_primary<.10 || p.radius_secondary<.08 || p.eccentricity>.35;
  if(smallRadius){
    const c=predictObservedRange?.(p);
    return c ? {...c,...display(c),omitted:[]} : null;
  }
  if(nearRocheReference && Object.entries(nearRocheReference.parameters).every(([key,value])=>p[key]===value)){
    const mode=p.distortion?(p.irradiation?'tides and heating':'tides'):(p.irradiation?'heating':'spherical');
    const curve={phases:nearRocheReference.phases,model:nearRocheReference.models[mode]};
    return {...display(curve),savedPreview:true,surfaceMode:mode,omitted:[],previewConfidence:'good'};
  }
  const eccentricSweep=predictEccentricSweep?.(p);
  if(eccentricSweep)return withConfidence({...eccentricSweep,...display(eccentricSweep),omitted:[]});
  const clear = clearUnheated(p);
  if (clear && !p.distortion) {
    // Two unheated spherical photospheres present constant projected light.
    const line = {phases:[-.5,.5],model:[1,1]};
    return {...display(line),flatSphere:true,omitted:[],previewConfidence:'good'};
  }
  if (!baseline && state.quality!=='preview' && !omitted.length) return null;
  // Epoch places observations in phase. The phase-domain geometry uses a relative origin.
  const geometry=clear ? {...p,epoch:0} : p;
  const sweep=predictTemperature?.(geometry);
  const surface=(sweep?.preferInOverlap ? sweep : null) ?? predictSurface?.(geometry) ?? predictRegional?.(geometry) ?? sweep;
  const sphere={...p,epoch:0,distortion:false,irradiation:false};
  const calibratedSphere=!omitted.length && (joint(sphere) ?? paired(sphere));
  const broad=!surface && !calibratedSphere && (predictBroad?.({...p,epoch:0}) ?? predictNear?.(p));
  if(!surface && !broad && nearTidalLimit(p))return null;
  const curve=surface || calibratedSphere || broad || predictDisplay(sphere) || (omitted.length && inSliderRanges(sphere) && discModel(sphere));
  if (!curve) return null;
  const scaled=display(curve);
  return withConfidence({...curve,...scaled,exploratory:!!(omitted.length||curve.exploratory),omitted:(surface || broad) ? [] : omitted});
}

// Both lists are sorted in phase. A single pass also handles the uneven grids
// produced while the exact curve is being refined.
function compareDisplayCurve(curve, obs, matchObservations=true) {
  const x=curve.phases, y=curve.model;
  const predicted=[];
  let j=0, numerator=0, denominator=0;
  for(let i=0;i<obs.phase.length;i++){
    const phase=obs.phase[i];
    while(j<x.length-2 && x[j+1]<phase)j++;
    const fraction=Math.max(0,Math.min(1,(phase-x[j])/(x[j+1]-x[j])));
    const flux=curve.averageAt ? curve.averageAt(phase) : y[j]+fraction*(y[j+1]-y[j]);
    const weight=obs.sigma ? 1/obs.sigma[i]**2 : 1;
    predicted.push(flux);numerator+=weight*obs.flux[i]*flux;denominator+=weight*flux*flux;
  }
  const scale=matchObservations ? numerator/denominator : 1;
  const modelAtData=predicted.map(f=>scale*f);
  return {phases:x,model:y.map(f=>scale*f),
          comparison:{...obs,model_at_data:modelAtData,residual:modelAtData.map((f,i)=>obs.flux[i]-f)}};
}

function showAgreement(preview, exact, complete) {
  const target=$('preview-agreement');
  target.hidden=!preview || !!preview.nearestSample;
  if(target.hidden)return;
  const x=preview.phases, y=preview.model;
  let j=0, squared=0;
  for (let i=0;i<exact.phases.length;i++) {
    const phase=exact.phases[i];
    while (j<x.length-2 && x[j+1]<phase) j++;
    const t=Math.max(0,Math.min(1,(phase-x[j])/(x[j+1]-x[j])));
    const delta=y[j]+t*(y[j+1]-y[j])-exact.model[i];
    squared+=delta*delta;
  }
  const rms=Math.sqrt(squared/exact.phases.length);
  const method=preview.grazingFit?'Direct + grazing correction':preview.multiband==='direct'?'Direct':preview.multiband==='corrected'?'Classic + Δ':'Preview';
  const progress=complete ? 'Final' : 'So far';
  target.textContent=progress+' · '+method+' vs PHOEBE · RMS '+(100*rms).toFixed(3)+'% of normalized flux · '+exact.phases.length+' phase points';
}

function timingDisplay() {
  if(ou5Band(state.dataset))return null; // An instantaneous curve cannot reproduce variable exposure times.
  if(examplesOnly() || (selectedBand()==='Johnson:V' && isHot(state.parameters) && hotNativeHistory.get(supportKey(state.dataset,state.parameters))===false))return null;
  const sameGeometry=(curve,ignorePeriod)=>matchesCurrentBand(curve) && curve?.parameters && curve.quality===state.quality && (curve.mesh_target??nativeTarget(state.parameters,state.quality,null))===nativeMesh() && curve.phases.length>=plotPhases() &&
    ['hot_atmosphere','hot_efficiency','hot_loghefrac','companion_atmosphere'].every(key=>curve.parameters[key]===state.parameters[key]) &&
    Object.keys(DEFAULTS).every(k=>k==='epoch'||(ignorePeriod && k==='period')||curve.parameters[k]===state.parameters[k]);
  const candidates=[state.result,previousExact,...Array.from(exactHistory.values()).reverse()];
  const exact=candidates.find(c=>sameGeometry(c,false));
  if(exact){
    return {...compareDisplayCurve(exact,normalizedData()),label:'Live · exact PHOEBE curve'};
  }
  const approximate=approximateView();
  if(approximate)return {...approximate,label:approximate.omitted.length?'Preview · spherical approximation':'Preview · approximate curve'};
  if(isHot(state.parameters)||state.dataset.integration_seconds)return null;
  const prior=candidates.find(c=>sameGeometry(c,true));
  if(prior)return {...compareDisplayCurve(prior,normalizedData()),prior:true,source:prior,label:'Preview · PHOEBE curve at previous period'};
  return null;
}

function releasePointer() {
  if (!pointerHeld) return;
  pointerHeld=false;
  recordModel();
  scheduleCompute(80);
}
window.addEventListener('pointerup',releasePointer);
window.addEventListener('pointercancel',releasePointer);
window.addEventListener('blur',releasePointer);

function toast(text) { $('toast').textContent=text; $('toast').hidden=false; clearTimeout(toastTimer); toastTimer=setTimeout(()=>$('toast').hidden=true,6500); }

function syncFullscreenButton() {
  const active=Boolean(document.fullscreenElement),button=$('fullscreen-button');
  button.innerHTML=`<span aria-hidden="true">⛶</span> ${active?'Exit fullscreen':'Fullscreen'}`;button.setAttribute('aria-pressed',String(active));
}

async function toggleFullscreen() {
  try {
    if(document.fullscreenElement)await document.exitFullscreen();
    else if(document.documentElement.requestFullscreen)await document.documentElement.requestFullscreen();
    else throw Error('Fullscreen is not supported by this browser.');
  } catch(error) {
    toast(colabNativeMode?'Fullscreen was blocked by the notebook host. Continue in the inline Colab workbench.':'Fullscreen was blocked by the browser. Use Full window for an app-only view.');
  }
  syncFullscreenButton();
}

function openFullWindow() {
  const opened=window.open(location.href,'_blank');
  if(opened)opened.opener=null;
  if(!opened)toast('The app-only window was blocked. Allow pop-ups, or continue in this workbench.');
}
const showSolveOrbit=bindSolveOrbit($('solve-sky'));
function status(text,kind='ready') {
  const iconClass=kind==='busy'?'solve-orbit':kind==='error'?'status-dot error':'status-dot';
  const icon=$('model-indicator');
  if(icon.className!==iconClass)icon.className=iconClass;
  showSolveOrbit(kind==='busy',state.parameters);
  $('model-status-text').textContent=text;
}
function cleanError(error) { return String(error).trim().split('\n').filter(Boolean).slice(-1)[0].replace(/^(ValueError|RuntimeError|PythonError):\s*/,''); }
function median(values) { const x=[...values].sort((a,b)=>a-b);const i=Math.floor(x.length/2);return x.length%2?x[i]:(x[i-1]+x[i])/2; }
function wrapPhase(value) { return ((value+.5)%1+1)%1-.5; }

// Fine sliders use integer ticks so small changes survive range-input rounding.
const timeSpans=['0.00001','0.001','0.01','0.1','1'];
const zoomOptions={
  period:{spans:[...timeSpans,'full'],fineSpan:'0.001',digits:7,unit:' d',fullStep:.01},
  epoch:{spans:timeSpans,wide:'1',fineSpan:'0.001',digits:7,unit:' d'},
  inclination:{spans:['1','5','full'],digits:2,unit:'°',fullStep:.1},
  eccentricity:{spans:['0.01','full'],digits:4,unit:'',fullStep:.001},
  omega:{spans:['5','20','full'],digits:1,unit:'°',fullStep:1},
  radius_primary:{spans:['0.01','0.05','full'],digits:4,unit:'',fullStep:.002},
  radius_secondary:{spans:['0.01','0.05','full'],digits:4,unit:'',fullStep:.002},
  fillout_factor:{spans:['0.01','0.05','full'],digits:4,unit:'',fullStep:.005},
  mass_ratio:{spans:['0.01','0.05','0.2','full'],digits:3,unit:'',fullStep:.01,hotStep:.001},
  primary_mass:{spans:['0.01','0.05','0.2','full'],digits:3,unit:' M☉',fullStep:.01},
  primary_teff:{spans:['500','2000','10000','full'],digits:0,hotTick:10,unit:' K',fullStep:10,hotStep:500},
  temperature_ratio:{spans:['0.001','0.005','0.02','full'],digits:4,unit:'',fullStep:.005,hotStep:.0001},
};
const zoomCenters={...DEFAULTS};
function zoomTick(options) { return (isHot(state.parameters) ? options.hotTick : null) ?? options.tick ?? 10**-options.digits; }
function valueAtZoomTick(key,count,options) {
  const center=zoomCenters[key];
  if(count===0)return center;
  // Preserve imported values between the rounded display grid points.
  const [base,exponent='0']=String(center).split('e');
  const decimals=(base.split('.')[1]?.length??0)-Number(exponent);
  const precision=Math.min(100,Math.max(options.digits,decimals));
  return Number((center+count*zoomTick(options)).toFixed(precision));
}
function centerSlider(key) {
  zoomCenters[key]=state.parameters[key];
  const control=parameterInputs.get(key);
  configureZoom(key,control);
}
function configureZoom(key,{range,min,max}) {
  const span=$(key+'-span').value, options=zoomOptions[key];
  const [lo,hi]=limitsFor(key,min,max,state.parameters);
  if(span==='full'){
    const step=state.parameters.semidetached && isRadius(key) ? .001
      : isHot(state.parameters) ? options.hotStep??options.fullStep : options.fullStep;
    Object.assign(range,{min:lo,max:hi,step});
  }else{
    const tick=zoomTick(options), ticks=Math.round(Number(span)/tick);
    const center=zoomCenters[key];
    Object.assign(range,{min:Math.max(-ticks,Math.ceil((lo-center)/tick-1e-7)),
                         max:Math.min(ticks,Math.floor((hi-center)/tick+1e-7)),step:1});
  }
}
function addZoom(row,key,title) {
  const tools=document.createElement('div');
  tools.className='slider-zoom';
  const fine=document.createElement('button');
  fine.type='button';fine.id=key+'-fine';fine.className='slider-fine';fine.textContent='Fine';
  fine.setAttribute('aria-label',title+' fine adjustment');
  fine.setAttribute('aria-controls','range-'+key);
  const select=document.createElement('select');
  select.id=key+'-span';
  select.setAttribute('aria-label',title+' drag range');
  const options=zoomOptions[key],wide=options.wide??'full';
  for(const span of options.spans)select.add(new Option(span==='full'?'Full range':'±'+span+options.unit,span));
  select.value=options.wide?options.fineSpan:'full';
  let lastFine=options.fineSpan??options.spans[0];
  const sync=()=>{
    if(select.value!==wide)lastFine=select.value;
    centerSlider(key);updateControlValues();
  };
  select.onchange=sync;
  fine.onclick=()=>{select.value=select.value===wide?lastFine:wide;sync();};
  fine.setAttribute('aria-pressed',String(select.value!==wide));
  tools.append(fine,select);row.append(tools);
}

function editParameterValue(p,key,value,keepCompanionTemperature) {
  if(key==='primary_teff' && isHot(p) && keepCompanionTemperature){
    const ratio=p.primary_teff*p.temperature_ratio/value;
    const [lo,hi]=hotLimits.temperature_ratio;
    if(!Number.isFinite(ratio)||ratio<lo||ratio>hi)return false;
    p.temperature_ratio=ratio;
  }
  p[key]=value;
  return true;
}
function renderControls() {
  for (const group of GROUPS) {
    const section=document.createElement('section');section.className='parameter-group';
    const heading=document.createElement('h3');heading.textContent=group.name;section.append(heading);
    for(const [key,label,min,max,step,digits,unit,help] of group.items) {
      const row=document.createElement('div');row.className='parameter';row.dataset.parameter=key;
      const top=document.createElement('div');top.className='parameter-label';
      const title=document.createElement('label');title.htmlFor=`number-${key}`;title.textContent=label;
      const box=document.createElement('span');box.className='value-box';
      const number=document.createElement('input');Object.assign(number,{type:'number',id:`number-${key}`,min,max,step,value:state.parameters[key]});number.setAttribute('aria-label',label);
      const suffix=document.createElement('span');suffix.textContent=unit;box.append(number,suffix);top.append(title,box);row.append(top);
      const range=document.createElement('input');
      Object.assign(range,{type:'range',id:`range-${key}`,min,max,step,value:state.parameters[key]});
      range.setAttribute('aria-label',`${label} slider`);row.append(range);
      const zoom=zoomOptions[key];
      if(zoom)addZoom(row,key,label);
      if(key==='primary_teff'){
        const wrap=document.createElement('div');wrap.id='hot-hold-companion-row';wrap.hidden=true;
        const hold=document.createElement('label');hold.className='slider-zoom';
        const box=document.createElement('input');Object.assign(box,{type:'checkbox',id:'hot-hold-companion',checked:true});
        box.onchange=updateControlValues;
        hold.append(box,' Keep companion temperature fixed');
        wrap.append(hold);row.append(wrap);
      }
      const hint=document.createElement('small');hint.className='parameter-help';hint.id='help-'+key;hint.textContent=help;
      number.setAttribute('aria-describedby',hint.id);range.setAttribute('aria-describedby',hint.id);
      row.title=help;row.append(hint);section.append(row);
      parameterInputs.set(key,{number,range,digits,min,max,title,hint});
      const update=(source)=>{
        const inTicks=zoom && source===range && $(key+'-span').value!=='full';
        const entered=source.valueAsNumber;
        const value=inTicks ? valueAtZoomTick(key,entered,zoom) : entered;
        const [lo,hi]=limitsFor(key,min,max,state.parameters);
        if(!Number.isFinite(value)||value<lo||value>hi) {
          updateControlValues();
          toast(`${label} must be between ${lo} and ${hi}. Using ${number.value}${unit}.`);
          return;
        }
        const holdCompanion=key==='primary_teff' && isHot(state.parameters) && $('hot-hold-companion').checked;
        if(!editParameterValue(state.parameters,key,value,holdCompanion)){
          updateControlValues();
          toast('This temperature would move T₂ / T₁ out of range. Turn off the companion temperature lock to keep the ratio instead.');
          return;
        }
        if(holdCompanion)centerSlider('temperature_ratio');
        if(zoom && source===number)centerSlider(key);
        updateControlValues();parametersChanged(source===range,false,key);
      };
      number.addEventListener('change',()=>update(number));
      range.addEventListener('pointerdown',()=>{
        pointerHeld=true;updateHistoryButtons();clearTimeout(computeTimer);
        loadActivePreview();
      });
      range.addEventListener('input',()=>update(range));
      range.addEventListener('change',()=>scheduleCompute(80));
    }
    $('parameter-controls').append(section);
  }
  for(const key of ['distortion','irradiation']) $(key).addEventListener('change',()=>{state.parameters[key]=$(key).checked;drawStarGuide(state.parameters);parametersChanged(false,true);});
  for(const radio of document.querySelectorAll('input[name="geometry"]'))radio.addEventListener('change',()=>{if(radio.checked)setGeometryMode(radio.value);});
  $('hot-settings').hidden=!colabNativeMode;
  $('hot-example-group').hidden=!colabNativeMode;
  $('hot-example-group').disabled=!colabNativeMode;
  for(const band of [...MODEL_BANDS].sort(compareBandLabels)){
    $('model-passband').add(new Option(bandLabel(band),band));
    if(colabNativeMode || ['Johnson:V','TESS:T','OGLE-IV:I','GaiaDR3:G','Kepler:mean'].includes(band))
      $('import-passband').add(new Option(bandLabel(band),band));
  }
  $('multiband-guide').hidden=$('download-guide').hidden=!colabNativeMode;
  $('preview-retry').onclick=()=>{
    loadActivePreview(true);
    previewChoiceChanged();
  };
  $('model-passband').onchange=()=>{
    const band=$('model-passband').value;
    if(!colabNativeMode || observationsOnly() || !bandSupported(band,state.parameters,colabNativeMode,state.dataset))return updateBandControls();
    state.parameters.model_passband=band;
    updateControlValues();parametersChanged(false,true,'model_passband');
  };
  $('companion-atmosphere').onchange=()=>{
    if(!pairedBandPreset(state.dataset)||!colabNativeMode||state.fitting)return updateControlValues();
    state.parameters.companion_atmosphere=$('companion-atmosphere').value;
    updateControlValues();parametersChanged(false,true,'companion_atmosphere');
  };
  $('hot-atmosphere').onchange=()=>{
    const value=$('hot-atmosphere').value;
    if(!colabNativeMode || pairedBandPreset(state.dataset) || modeOf(state.parameters)!=='detached')return updateControlValues();
    const next=switchPrimaryAtmosphere(state.parameters,value,hotSettingsSnapshot,parameterInputs);
    state.parameters=next.parameters;
    hotSettingsSnapshot=next.snapshot;
    if(value==='standard' && hotSettingsSnapshot)toast('Standard atmosphere uses standard-range values. Your hot-primary settings are saved for switching back.');
    Object.keys(zoomOptions).forEach(centerSlider);
    updateControlValues();parametersChanged(false,true,'hot_atmosphere');
  };
  for(const [id,key,lo,hi] of [['hot-efficiency','hot_efficiency',0,1],['hot-helium','hot_loghefrac',-1.55,-.42]]){
    $(id).onchange=()=>{
      const value=$(id).valueAsNumber;
      if(!isHot(state.parameters)||!Number.isFinite(value)||value<lo||value>hi)return updateControlValues();
      state.parameters[key]=value;parametersChanged(false,true,key);
    };
  }
  $('donor').addEventListener('change' ,()=>{state.parameters.donor=$('donor').value;updateControlValues();parametersChanged(false,true,'donor');});
  updateControlValues();
}

function setGeometryMode(mode) {
  const prior=modeOf(state.parameters);if(mode===prior)return;
  if(isHot(state.parameters)){updateControlValues();toast("Select Standard atmosphere before changing geometry.");return;}
  state.parameters=switchModelGeometry(state.parameters,mode,modeSnapshots,DEFAULTS);
  Object.keys(zoomOptions).forEach(centerSlider);
  updateControlValues();
  parametersChanged(false,true,'geometry');
}

const drawStarGuide=bindStarGuide($('star-shape'),$('star-view'));
drawOrbitViewer=bindOrbitViewer(()=>{
  const parameters=state.parameters;
  const pack=(curve,label)=>({parameters,curve,label,phaseWindowStart:phaseStart(plotSettings.shiftedPhase),surface:{...orbitSurface,detail:orbitDetail}});
  const partial=exactPartial?.revision===state.revision?exactPartial:null;
  const completed=state.result?.revision===state.revision &&
    Object.keys(DEFAULTS).every(k=>state.result.parameters?.[k]===parameters[k])?state.result:null;
  const timing=timingRevision===state.revision && !liveTiming?.prior?liveTiming:null;
  if(partial)return pack(partial,'PHOEBE in progress · '+partial.phases.length+' computed phases');
  if(completed)return pack(completed,'PHOEBE · '+completed.quality+' resolution · '+completed.phases.length+' computed phases');
  if(dragView)return pack(dragView,previewLabel());
  if(timing)return pack(timing,timing.label);
  return pack(null,'No curve for the current settings yet.');
},()=>scheduleOrbitSurface(0,true),detail=>{
  const resolved=detail==='high'?'high':'preview';
  if(resolved===orbitDetail)return;
  orbitDetail=resolved;scheduleOrbitSurface(0,true);
});
function updateControlValues() {
  const hot=isHot(state.parameters);
  $('hot-atmosphere').value=state.parameters.hot_atmosphere??'standard';
  $('hot-extras').hidden=!hot;
  $('hot-hold-companion-row').hidden=!hot;
  $('hot-efficiency').value=state.parameters.hot_efficiency??1;
  $('hot-helium').value=state.parameters.hot_loghefrac??-.97;
  $('hot-helium').disabled=state.parameters.hot_atmosphere!=='tmap_sdO';
  const hotSpec=selectedBand()==='Johnson:V' && hotPreviewSpecs.find(m=>m.atlas_id===state.dataset?.atlas_id&&m.mode===state.parameters.hot_atmosphere&&m.accepted);
  const targets={mass_ratio:'q',primary_mass:'M₁ (M☉)',primary_teff:'T₁ (K)',secondary_teff:'T₂ (K)',hot_efficiency:'heating'};
  $('hot-preview-note').textContent=hotSpec && !examplesOnly() ?
    'Local preview ranges at the tested geometry · '+hotSpec.keys.map((k,i)=>targets[k]+' '+hotSpec.lo[i]+'–'+hotSpec.hi[i]).join(' · '):'';

  $('hot-atmosphere').disabled=!!ou5Band(state.dataset)||pairedBandPreset(state.dataset)||modeOf(state.parameters)!=='detached'||state.fitting;
  updateBandControls();
  for(const [key,{number,range,digits,min,max}] of parameterInputs) {
    const zoom=zoomOptions[key];
    const value=state.parameters[key];
    if(isRadius(key)){
      const [lo,hi]=limitsFor(key,min,max,state.parameters);
      number.min=range.min=lo;number.max=range.max=hi;
      range.step=state.parameters.semidetached ? .001 : .002;
      number.step=state.parameters.semidetached ? 'any' : .002;
    }
    if(hotLimits[key]){
      const [lo,hi]=limitsFor(key,min,max,state.parameters);
      number.min=lo; number.max=hi;
    }
    const span=zoom ? $(key+'-span').value : 'full';
    const displayDigits=hotLimits[key] && (hot || span!=='full') ? zoom.digits : digits;
    number.value=(zoom || (isRadius(key)&&state.parameters.semidetached)) && Number(value.toFixed(displayDigits))!==value ? String(value) : value.toFixed(displayDigits);
    if(zoom){
      configureZoom(key,{range,min,max});
      number.step=zoomTick(zoom);
      const fine=span!==(zoom.wide??'full');
      $(key+'-fine').setAttribute('aria-pressed',String(fine));
      $(key+'-fine').title=fine ? 'Return to the wider drag range' : 'Narrow drag range around this value';
      if(key==='epoch'||key==='period')number.classList.add('time-value');
      range.setAttribute('aria-valuetext',number.value+zoom.unit);
      if(key==='epoch'){
        range.hidden=state.dataset?.x_kind!=='time';
        $('epoch-span').parentElement.hidden=range.hidden;
      }
    }
    range.value=zoom && span!=='full'
      ? Math.round((value-zoomCenters[key])/zoomTick(zoom)) : value;
    const width=Number(range.max)-Number(range.min);
    range.style.setProperty('--fill',(width>0 ? 100*(Number(range.value)-Number(range.min))/width : 0)+'%');
  }
  const primary=state.parameters.primary_teff, ratio=state.parameters.temperature_ratio;
  parameterInputs.get('temperature_ratio').hint.textContent=hot
    ? `Unheated companion temperature: ${Math.round(primary*ratio).toLocaleString()} K. ${$('hot-hold-companion').checked ? 'Editing the primary adjusts this ratio to keep the companion temperature fixed.' : 'Editing the primary at fixed ratio also changes the companion temperature.'}`
    : 'Watch the relative depths of the two eclipses.';
  const mode=modeOf(state.parameters),contact=mode==='contact',semi=mode==='semi';
  $('geometry-'+mode).checked=true;$('donor').value=state.parameters.donor;$('donor-row').hidden=!semi;
  for(const radio of document.querySelectorAll('input[name="geometry"]'))radio.disabled=state.fitting||pairedBandPreset(state.dataset)||!!ou5Band(state.dataset)||!MODEL_BANDS.includes(selectedBand());
  $('geometry-explanation').textContent=contact
    ? 'Contact: one fill-out factor controls the connected common envelope.'
    : semi
    ? `Semi-detached: the ${state.parameters.donor} fills its Roche lobe; adjust the other star with its one visible radius control.`
    : 'Detached: adjust both stellar radii independently.';
  for(const [key,ordinary] of [['radius_primary','Primary radius / separation'],['radius_secondary','Secondary radius / separation']]){
    const item=parameterInputs.get(key),free=semi && key===(state.parameters.donor==='primary'?'radius_secondary':'radius_primary');
    const name=free ? `Free ${key==='radius_primary'?'primary':'secondary'} radius / separation` : ordinary;
    item.title.textContent=name;item.number.setAttribute('aria-label',name);item.range.setAttribute('aria-label',name+' slider');
    item.hint.textContent=free ? `At this mass ratio the free star reaches its Roche lobe at R/a = ${freeLobeRadius(state.parameters.mass_ratio,state.parameters.donor).toFixed(4)}.` : key==='radius_primary' ? 'Larger stars generally make broader eclipses.' : 'Compare the eclipse widths and depths.';
    item.hint.parentElement.title=item.hint.textContent;
  }
  $('distortion').checked=state.parameters.distortion;$('irradiation').checked=state.parameters.irradiation;
  $('distortion').disabled=mode!=='detached' || state.fitting;
  document.querySelector('[data-parameter="radius_primary"]').hidden=contact || (semi&&state.parameters.donor==='primary');
  document.querySelector('[data-parameter="radius_secondary"]').hidden=contact || (semi&&state.parameters.donor==='secondary');
  for(const key of ['eccentricity','omega'])document.querySelector(`[data-parameter="${key}"]`).hidden=mode!=='detached';
  document.querySelector('[data-parameter="fillout_factor"]').hidden=!contact;
  const freeRadius=state.parameters.donor==='primary'?'radius_secondary':'radius_primary';
  const allowed=contact?new Set(['inclination','fillout_factor','temperature_ratio','mass_ratio']):semi?new Set(['inclination',freeRadius,'temperature_ratio','mass_ratio','period']):null;
  const expandedKeys=colabNativeMode?['primary_teff','epoch','primary_mass']:[];
  for(const input of document.querySelectorAll('input[name=fit]'))input.closest('label').hidden=allowed?!(allowed.has(input.value)||expandedKeys.includes(input.value)):input.value==='fillout_factor';
  document.querySelector('input[name=fit][value="radius_primary"]').closest('label').querySelector('strong').textContent='Primary radius / separation';
  document.querySelector('input[name=fit][value="radius_secondary"]').closest('label').querySelector('strong').textContent='Secondary radius / separation';
  if(semi){
    const freeFit=document.querySelector(`input[name=fit][value="${freeRadius}"]`);
    freeFit.closest('label').querySelector('strong').textContent=`Free ${freeRadius==='radius_primary'?'primary':'secondary'} radius`;
  }
  $('fit-scope').textContent=contact
    ? 'Use Fit inclination only to keep the period, epoch, temperatures and shape fixed, or select parameters for a joint fit. The final curve and residuals use 513 native phases.'
    : semi
    ? `Semi-detached fits keep the ${state.parameters.donor} donor on its native Roche constraint and can move inclination, the free-star radius, temperature ratio, mass ratio or period. Use Fit inclination only to freeze everything else. The final curve is recomputed natively at 513 phases.`
    : 'Choose detached model parameters and a phase budget, or use Fit inclination only to freeze everything else. Every observation contributes; the final curve, residuals and CSV are recomputed natively at 513 phases.';
  $('example-button').disabled=state.fitting;$('browse-examples').disabled=state.fitting||!exampleCatalogReady;
  drawStarGuide(state.parameters);
}

function previewLabel() {
  if(dragView?.ou5Preview){
    if(dragView.interpolated)return 'Local preview · '+bandLabel(dragView.passband)+' · timing uncertain · native on release';
    const kind=dragView.nearestSample?'Nearest native sample':'Native preview';
    return kind+' · '+bandLabel(dragView.passband)+' · '+dragView.sampleInclination.toFixed(1)+'°'+
      (fitBandMismatch()?' · shape only':'')+' · exact on release';
  }
  if(dragView?.multiband){
    const method=dragView.multiband==='corrected'?'Classic + Δ':'Direct';
    if(dragView.grazingFit && !dragView.outside)return 'Amber · '+bandLabel(dragView.passband)+' · Direct + grazing correction';
    return 'Red · experimental '+bandLabel(dragView.passband)+' · '+method+
      (dragView.outside?' · outside training range':'');
  }
  if(dragView?.hotLocal)return 'Amber · local hot-star preview · exact on release';
  if(dragView?.hotWide){
    const labels={good:'Green · tested',caution:'Yellow · caution',outside:'Red · unvalidated'};
    return labels[previewTier(dragView)]+' · wide hot-star Johnson V preview';
  }
  if(dragView?.prior)return 'Previous-period PHOEBE curve · current period awaiting native calculation';
  if(dragView?.ordinaryAtmosphereRefused)return 'Red · unvalidated preview · native atmosphere refused these settings';
  if(dragView?.sessionRadius)return 'Yellow · session Johnson V radius preview · exact on release';
  if(dragView?.semiRadius)return 'Yellow · tested Johnson V radius preview · exact on release';
  if(dragView?.ordinaryPreview)return 'Red · unvalidated ordinary-binary preview';
  if(dragView?.ordinaryPartial) {
    const limits=[...(dragView.omitted||[]).map(effect=>effect+' omitted')];
    if(dragView.primaryMassHeld)limits.push('primary mass held at '+dragView.primaryMassHeld+' M☉');
    return 'Red · shipped preview · '+limits.join(', ');
  }
  const confidence=previewTier(dragView),prefix=confidence==='good'?'Green · tested preview':confidence==='caution'?'Yellow · caution preview':'Red · unvalidated preview';
  if(dragView?.primaryMassHeld!=null)return `${prefix} · light curve holds mass at ${dragView.primaryMassHeld} M☉ · exact on release`;
  if(dragView?.grazingGuide)return 'Red · grazing-eclipse guide · native PHOEBE on release';
  if(dragView?.kicSketch)
    return `Red · rough KIC preview · ${dragView.surfaceMode} · exact on release`;
  if(dragView?.longContact)
    return 'Red · blackbody guide for a long-period contact trial · geometry not established';
  if(dragView?.blackbodyGuide)
    return 'Red · approximate blackbody guide · native atmosphere on release';
  if(dragView?.catalogRange)
    return `Red · approximate ${dragView.surfaceMode}${dragView.narrowEclipseGuide ? ' · narrow eclipse guide' : ''} · native PHOEBE on release`;
  if(dragView?.contactTemperatureSketch)
    return 'Red · rough contact preview · temperature-adjusted · exact on release';
  if(dragView?.primaryTemperatureSketch)
    return 'Red · rough temperature preview from the last exact curve · exact on release';
  if(dragView?.primaryTemperatureTrack)
    return 'Yellow · '+dragView.surfaceMode+' · exact on release';
  if(dragView?.surfaceRegion==='KIC 4544587 neighborhood')
    return `${prefix} · KIC 4544587 · tides and heating · exact on release`;
  if(dragView?.observedRange)return `${prefix} · ${dragView.surfaceMode} · exact on release`;
  if(state.parameters.contact)return `${prefix} · contact envelope · native validation required`;
  if(state.parameters.semidetached)return `${prefix} · semi-detached · ${state.parameters.donor} donor · native validation required`;
  if (dragView.savedPreview) return 'Saved PHOEBE preview · '+dragView.surfaceMode+' · 256 phases';
  if (dragView.flatSphere) return 'Spherical preview · no heating or eclipses';
  return dragView?.surfaceMode ? `${prefix} · `+dragView.surfaceMode+(dragView.surfaceRegion?' · '+dragView.surfaceRegion:'')+(state.quality==='refined'?' · preview model':'') : dragView?.omitted?.length
    ? 'Approximate spherical curve · '+dragView.omitted.join(' and ')+' omitted'+(dragView.atEdge?' · atmosphere clamped':'')
    : dragView?.exploratory
    ? ['Approximate · eight-slider neural preview', dragView.periodOutside ? 'outside joint training periods' : '', dragView.atEdge ? 'atmosphere clamped' : ''].filter(Boolean).join(' · ')
    : 'Approximate · drag preview';
}

function refreshPreview() {
  if (!state.dataset || state.fitting ||
      state.result?.revision===state.revision || exactPartial?.revision===state.revision ||
      timingRevision===state.revision) return;
  const curve=approximateView();
  if (!curve) {
    if(unphysicalReason())labelCurve(unphysicalReason());
    else if(nearTidalLimit(state.parameters) || secondaryOverflows(state.parameters))labelCurve(nearLimitLabel(state.parameters));
    return;
  }
  dragView=curve;
  labelCurve(previewLabel());
  $('plot-placeholder').hidden=true;
  drawPlots();
}

function previewChoiceChanged() {
  indicator.update();
  const exact=currentExact();
  if(!exact)return redrawPreview();
  // A preview choice is display-only. Keep the native result and compare the
  // newly selected method against it without starting another calculation.
  const preview=approximateView();
  showAgreement(preview,exact,true);
  if(!preview && usesMultiband()){
    const note=$('preview-agreement');
    note.textContent=multiband.reason();
    note.hidden=false;
  }
}

function redrawPreview() {
  if(!state.dataset || state.fitting || currentExact() || nativeFailureRevision===state.revision)return;
  if(timingRevision===state.revision) {
    liveTiming=timingDisplay();
    dragView=liveTiming?.omitted ? liveTiming : null;
  } else dragView=approximateView();
  const partial=exactPartial?.revision===state.revision ? exactPartial : null;
  if(partial)labelCurve('PHOEBE model · '+partial.phases.length+' points');
  else if(dragView)labelCurve(previewLabel());
  else if(liveTiming && timingRevision===state.revision)labelCurve(liveTiming.label);
  else labelCurve(unphysicalReason() || (atmosphereRefusalRevision===state.revision ? 'Native atmosphere refused these settings' : unavailableReason()));
  if(dragView)$('plot-placeholder').hidden=true;
  drawPlots();
}

// The correction needs both the selected filter and Classic V. Direct has
// no such dependency. Only retry the files that failed for this selection.
function classicDownload(kind, load, install, retry) {
  const previous=classicDownloads.get(kind);
  if(previous && !(retry && previous.failed))return previous;
  const entry=previewDownload(load,indicator.update,retry);
  classicDownloads.set(kind,entry);
  entry.promise.then(()=>{
    if(entry.value)install(entry.value);
    if(indicator.includes(entry))previewChoiceChanged();
  });
  return entry;
}

function loadActivePreview(retry=false) {
  const band=selectedBand(), p=state.parameters, entries=[];
  if(!usesMultiband())multiband.reset();
  if(!state.dataset || examplesOnly() || twoBlackbodies())return indicator.select([]);
  if(ou5Band(state.dataset)){
    return indicator.select(colabNativeMode ? [ou5Samples.select(band,retry)] : []);
  }
  if(usesMultiband()){
    entries.push(multiband.prepare(p,band,previewMethod(),retry));
    if(previewMethod()==='direct')return indicator.select(entries);
  }else if(band!=='Johnson:V')return indicator.select([]);

  if(p.semidetached){
    entries.push(classicDownload('radius',async request=>{
      const response=await request(new URL('../experiment/semi-radius.json',import.meta.url));
      if(!response.ok)throw Error(response.status);
      return makeSemiRadiusPredictor(await response.json());
    },value=>predictSemiRadius=value,retry));
  }
  if(isHot(p)){
    const tables=globalThis.PHOEBE_COLAB_NATIVE?.table_sha256;
    if(colabNativeMode && tables?.['Johnson:V'] && tables['Bolometric:900-40000']){
      entries.push(classicDownload('hot',loadHotWidePreview,value=>hotWidePreview=value,retry));
    }
  }else{
    entries.push(classicDownload('ordinary',async request=>{
      const {loadOrdinaryPreview}=await import('../experiment/ordinary/preview.mjs');
      return loadOrdinaryPreview(request);
    },value=>ordinaryPredictor=value,retry));
  }
  indicator.select(entries);
}

function unavailableReason() {
  if(nativeFailureRevision===state.revision)return 'Native '+bandLabel(selectedBand())+' unavailable for these settings';
  if(isK2())return 'K2 observations only · no native model or preview';
  if(twoBlackbodies() && !examplesOnly())return 'Preview unavailable for two blackbodies · release for native PHOEBE';
  if(modelBandUnchosen())return 'Choose a model passband to compare with these observations';
  if(bandUnavailable() && !observationsOnly())return 'No live '+bandLabel(selectedBand())+' curve with these settings';
  if(examplesOnly())return state.dataset?.saved_starter ? 'Saved starter · live calculations unavailable' : 'Published observations only · no matched native passband for this example';
  if(ou5Band(state.dataset))return ou5Samples.note(selectedBand(),state.dataset,state.parameters);
  if(usesMultiband())return (multiband.reason() || 'Preview unavailable')+' · release for native PHOEBE';
  if(selectedBand()!=='Johnson:V')return 'No instant preview in '+bandLabel(selectedBand())+' · release for native PHOEBE';
  if(isHot(state.parameters))return 'No validated instant preview for these settings · release for native PHOEBE';
  const invalid=unphysicalReason();if(invalid)return invalid;
  if(state.parameters.primary_mass!==1.2 || state.parameters.primary_teff!==6300)
    return 'No validated preview at this stellar mass or temperature · release for exact PHOEBE';
  if(state.parameters.contact)return 'Contact preview unavailable outside its validated domain · release for native PHOEBE';
  if(state.parameters.semidetached)return 'Semi-detached preview unavailable outside its validated domain · release for native PHOEBE';
  if (state.quality!=='preview') return 'Drag preview unavailable · choose Preview quality';
  if (artifact.pairs && (state.parameters.eccentricity!==0 || state.parameters.omega!==90))
    return 'Drag preview unavailable for this combination · release for PHOEBE';
  const fixedLabel={eccentricity:'eccentricity',mass_ratio:'mass ratio',period:'period',
    omega:'periastron angle',epoch:'epoch',distortion:'tidal distortion',irradiation:'irradiation'};
  for (const [k,v] of Object.entries(artifact.fixed)) {
    if(state.parameters[k]!==v) return `Drag preview unavailable · requires ${fixedLabel[k]} ${v===false?'off':v}`;
  }
  return 'Drag preview unavailable · waiting for PHOEBE';
}
function parametersChanged(slider=false,physics=false,key=null) {
  if(examplesOnly()){
    if(state.result || state.current){state.revision++;state.result=null;exactPartial=null;dragView=null;}
    state.queued=false;updateExportButtons();updateStats();labelCurve(unavailableReason());drawPlots();return;
  }
  if(!pointerHeld) {
    recordModel();
    loadActivePreview();
  }
  previousReference=latestFit||latestCompleted;
  $('preview-agreement').hidden=true;
  const interrupt=physics && state.current?.type==='compute' &&
    (state.current.mode!==modeOf(state.parameters) || (state.current.tides && !state.parameters.distortion) || (state.current.heating && !state.parameters.irradiation));
  if(physics && key==='geometry' && !interrupt){clearTimeout(engineRestartTimer);engineRestartTimer=null;}
  exactPartial=null;
  state.revision++;
  updateExportButtons();
  $('fit-button').disabled=true;
  timingRevision=!ou5Band(state.dataset) && (key==='epoch'||key==='period') ? state.revision : -1;
  liveTiming=timingRevision===state.revision ? timingDisplay() : null;
  if(timingRevision===state.revision)dragView=liveTiming?.omitted ? liveTiming : null;
  else dragView=slider || physics || state.parameters.distortion || state.parameters.irradiation || clearUnheated(state.parameters) ? approximateView() : null;
  labelCurve(dragView ? previewLabel() : unphysicalReason() || (
    liveTiming ? (liveTiming.prior?'Previous-period PHOEBE curve':'Exact PHOEBE curve · updated phases') :
    usesMultiband() || ou5Band(state.dataset) ? unavailableReason() :
    (nearTidalLimit(state.parameters) || secondaryOverflows(state.parameters)) ? nearLimitLabel(state.parameters) :
    matchesCurrentBand(previousExact) ? 'Previous PHOEBE curve · awaiting recalculation' :
    slider ? unavailableReason() : 'Waiting for PHOEBE'));
  if(dragView) $('plot-placeholder').hidden=true;
  status('Parameters changed · waiting for PHOEBE','busy');
  scheduleOrbitSurface();
  drawPlots();updateStats();
  if(!pointerHeld){
    if(interrupt){
      clearTimeout(computeTimer);clearTimeout(engineRestartTimer);
      // Surface generation cannot be cancelled cooperatively. Delay engine
      // replacement until rapid geometry changes settle on one final mode.
      engineRestartTimer=setTimeout(()=>{
        engineRestartTimer=null;
        const current=state.current;
        if(current?.type==='compute' && current.mode!==modeOf(state.parameters))startEngine();
        else if(state.busy)state.queued=true;
        else requestModel('compute');
      },500);
      status('Geometry changed · safely stopping the previous PHOEBE model','busy');
      return;
    }
    if(!slider && restoreExact()){
      if(engineFailed){startEngine();restoreExact();}
      return;
    }
    if(engineFailed){startEngine();return;}
    scheduleCompute();
  }
}
function scheduleCompute(delay=450) {clearTimeout(computeTimer);computeTimer=setTimeout(()=>requestModel('compute'),delay);}

function scheduleOrbitSurface(delay=350,retry=false) {
  clearTimeout(surfaceTimer);
  if(examplesOnly()){orbitSurface={key:null,geometryKey:null,detail:orbitDetail,displayDetail:null,status:'idle',mesh:null,error:null,id:null};return;}
  if(unphysicalReason()){orbitSurface={key:null,geometryKey:null,detail:orbitDetail,displayDetail:null,status:'idle',mesh:null,error:null,id:null};drawOrbitViewer();return;}
  const geometryKey=surfaceGeometryKey(state.parameters),key=geometryKey?`${geometryKey}/${orbitDetail}`:null;
  if(!key){orbitSurface={key:null,geometryKey:null,detail:orbitDetail,displayDetail:null,status:'idle',mesh:null,error:null,id:null};drawOrbitViewer();return;}
  if(orbitSurface.key!==key){
    const keep=orbitSurface.geometryKey===geometryKey?orbitSurface.mesh:null;
    orbitSurface={key,geometryKey,detail:orbitDetail,displayDetail:keep?orbitSurface.displayDetail:null,status:'pending',mesh:keep,error:null,id:null};drawOrbitViewer();
  }
  else if(orbitSurface.status==='ready' || (orbitSurface.status==='pending'&&orbitSurface.id) || (!retry&&orbitSurface.status==='error'))return;
  else if(retry&&orbitSurface.status==='error')orbitSurface={...orbitSurface,status:'pending',error:null,id:null};
  surfaceTimer=setTimeout(requestOrbitSurface,delay);
}

function requestOrbitSurface() {
  const geometryKey=surfaceGeometryKey(state.parameters),key=geometryKey?`${geometryKey}/${orbitDetail}`:null;
  if(!key || key!==orbitSurface.key)return;
  if(!state.ready || state.busy){surfaceTimer=setTimeout(requestOrbitSurface,400);return;}
  const id=`surface-${++surfaceRequest}`;
  orbitSurface={...orbitSurface,key,geometryKey,detail:orbitDetail,status:'pending',error:null,id};drawOrbitViewer();
  state.worker.postMessage({type:'surface',id,payload:{parameters:{...state.parameters},triangles:orbitDetail==='high'?1500:500}});
}
function setBusy(busy,fitting=false) {
  state.busy=busy;state.fitting=fitting;updateHistoryButtons();
  $('fit-button').disabled=examplesOnly()||fitBandMismatch()||isHot(state.parameters)||!state.ready||busy||state.result?.revision!==state.revision;
  $('fit-inclination-only').disabled=examplesOnly()||fitBandMismatch()||isHot(state.parameters)||busy;
  $('stop-button').hidden=!busy;
  document.querySelectorAll('.quality').forEach(button=>{button.disabled=fitting;});
  $('tidal-phases').disabled=fitting;
  updateMeshAdvice();
  $('surface-workers').disabled=fitting||Number($('surface-workers').dataset.supportedWorkers||1)<=1;Object.keys(zoomOptions).forEach(key=>{$(key+'-span').disabled=$(key+'-fine').disabled=fitting;});
  $('example-choice').disabled=fitting;
  updateBandControls();
  $('import-button').disabled=fitting;$('example-button').disabled=fitting;$('browse-examples').disabled=fitting||!exampleCatalogReady;$('reset-button').disabled=fitting;
  for(const {number,range} of parameterInputs.values()) {number.disabled=fitting;if(range)range.disabled=fitting;}
  for(const radio of document.querySelectorAll('input[name="geometry"]'))radio.disabled=fitting||pairedBandPreset(state.dataset)||!!ou5Band(state.dataset)||!MODEL_BANDS.includes(selectedBand());
  $('donor').disabled=fitting;$('distortion').disabled=fitting || modeOf(state.parameters)!=='detached';$('irradiation').disabled=fitting;
}

function startEngine() {
  clearTimeout(engineRestartTimer);engineRestartTimer=null;
  clearDisplay();exactPartial=null;engineFailed=false;
  clearInterval(elapsedTimer);
  if(state.worker)state.worker.terminate();
  if(orbitSurface.key)orbitSurface={...orbitSurface,status:'pending',mesh:null,error:null,id:null};
  state.ready=false;setBusy(false);state.queued=false;state.current=null;
  refreshPreview();
  $('engine-banner').hidden=false;$('engine-retry').hidden=true;
  $('engine-pill').innerHTML=colabNativeMode?'<span class="status-dot loading"></span>Connecting to Colab native engine':'<span class="status-dot loading"></span>Loading browser engine';
  status(colabNativeMode?'Connecting to native PHOEBE in this Colab runtime…':'Starting the browser engine…','busy');
  state.worker=createScientificEngine(new URL('./engine.worker.js?v=switch-safe1',import.meta.url));
  const worker=state.worker;
  state.worker.onmessage=({data})=>{
    if(worker!==state.worker)return;
    if(data.type==='status') {$('engine-title').textContent=data.title;$('engine-detail').textContent=data.detail;return;}
    if(data.type==='ready') {
      state.ready=true;$('engine-banner').hidden=true;
      if(colabNativeMode)applyColabWorkerStatus(document,data);
      $('engine-pill').innerHTML=colabNativeMode?'<span class="status-dot"></span>Colab native engine ready':'<span class="status-dot"></span>Browser engine ready';
      requestModel('compute');scheduleOrbitSurface();return;
    }
    if(data.type==='fatal') {
      engineFailed=true;state.ready=false;setBusy(false);$('engine-title').textContent='The scientific engine could not start';$('engine-detail').textContent=cleanError(data.error);$('engine-retry').hidden=false;
      $('engine-pill').innerHTML='<span class="status-dot error"></span>Engine unavailable';status(cleanError(data.error),'error');return;
    }
    if(data.type==='surface_result') {
      const geometryKey=surfaceGeometryKey(state.parameters),key=geometryKey?`${geometryKey}/${orbitDetail}`:null;
      if(data.id===orbitSurface.id && key===orbitSurface.key){
        orbitSurface={...orbitSurface,status:'ready',mesh:data.value,displayDetail:orbitDetail,error:null};drawOrbitViewer();renderOrbitSummary();
      }
      return;
    }
    if(data.type==='surface_error') {
      const geometryKey=surfaceGeometryKey(state.parameters),key=geometryKey?`${geometryKey}/${orbitDetail}`:null;
      if(data.id===orbitSurface.id && key===orbitSurface.key){
        orbitSurface={...orbitSurface,status:'error',error:cleanError(data.error)};drawOrbitViewer();
      }
      return;
    }
    if(data.id!==state.current?.id)return;
    if(data.type==='fit_parameters') {
      const current=state.current;
      if(!requestMatches(current,state.revision,modeOf(state.parameters)) || current.stopped){
        state.current=null;setBusy(false);requestModel('compute');return;
      }
      if(current.expanded) {
        // Do not adopt parameters if the remaining bands/RVs fail or the fit is stopped.
        status('Fit search complete · calculating the final native curves','busy');
        state.worker.postMessage({type:'continue',id:current.id});
        return;
      }
      state.parameters={...data.parameters};
      recordModel();
      current.revision=++state.revision;
      Object.keys(zoomOptions).forEach(centerSlider);
      updateControlValues();clearDisplay();
      dragView=approximateView();
      if(dragView)labelCurve(previewLabel());
      else if(previousExact)labelCurve('Previous PHOEBE curve · drawing fitted parameters');
      drawPlots();updateStats();
      status('Fit search complete · drawing the fitted PHOEBE curve','busy');
      state.worker.postMessage({type:'continue',id:current.id});
      return;
    }
    if(data.type==='partial') {
      const current=state.current;
      const advance=()=>{
        if(current!==state.current)return;
        if(!requestMatches(current,state.revision,modeOf(state.parameters)) || pointerHeld || state.queued || current.stopped) {
          state.worker.postMessage({type:'release',id:current.id});
          state.current=null;setBusy(false);
          if(current.stopped && current.revision===state.revision) {
            status('Refinement stopped · change a parameter to recalculate');
          } else if(state.queued && !pointerHeld) {
            state.queued=false;requestModel('compute');
          }
          return;
        }
        state.worker.postMessage({type:'continue',id:current.id});
      };
      if(!current.expanded && requestMatches(current,state.revision,modeOf(state.parameters)) && !pointerHeld && !current.stopped &&
          (!colabNativeMode || (matchesCurrentBand(data) && cadenceMatches(data)))) {
        // The worker already scaled this partial curve to the observations.
        exactPartial={revision:current.revision,passband:data.passband,integration_seconds:data.integration_seconds,...compareDisplayCurve(data,normalizedData(),false)};
        previousExact=exactPartial;
        if(timingRevision===state.revision){
          liveTiming={...exactPartial,label:`Preview · ${data.phases.length}-point PHOEBE curve`};
        }
        $('plot-placeholder').hidden=true;
        showAgreement(dragView,exactPartial,false);
        labelCurve(`PHOEBE model · ${data.phases.length} points`);
        status(`Exact PHOEBE · ${data.phases.length} of ${current.plotCount} phase points`,'busy');
        drawPlots();updateStats();
      }
      setTimeout(advance,35);
      return;
    }
    if(data.type==='progress' && (state.current.revision!==state.revision || exactPartial || state.current.stopped))return;
    if(data.type==='progress') {status(data.stage||`Fitting · model evaluation ${data.evaluation} · RMS ${Number(data.rms).toFixed(4)}`,'busy');return;}
    if(data.type==='result' && !state.current.stopped && requestMatches(state.current,state.revision,modeOf(state.parameters)) &&
        (!matchesCurrentBand(data.result) || !cadenceMatches(data.result))){
      const mismatch=!matchesCurrentBand(data.result)?'passband':'observation cadence';
      data={type:'error',error:'PHOEBE returned the wrong '+mismatch+'. The curve was discarded.'};
    }
    if(data.type==='result') {
      const current=state.current;
      const matches=!current.stopped && requestMatches(current,state.revision,modeOf(state.parameters));
      state.current=null;
      setBusy(false);
      if(matches) {
        if(current.expanded) {
          state.parameters={...data.result.parameters};
          state.revision++;
          Object.keys(zoomOptions).forEach(centerSlider);
          updateControlValues();
        }
        const preview=dragView;
        atmosphereRefusalRevision=-1;
        clearDisplay();exactPartial=null;state.result=data.result;
        const key=supportKey(state.dataset,state.parameters);
        nativeFailureRevision=-1;
        if(selectedBand()==='Johnson:V' && key && data.result.native_python && data.result.hot_atmosphere===state.parameters.hot_atmosphere &&
           data.result.quality==='refined' && data.result.phases.length===513 && hotNativeHistory.get(key)!==false){
          hotNativeHistory.set(key,true);
        }
        showAgreement(preview,state.result,true);state.result.revision=state.revision;
        rememberExact(state.result);
        const fittedGamma=data.result.fit?.systemic_velocity_kms;
        if(current.rvSource&&current.rvSource===activeVelocity(state.dataset)&&Number.isFinite(fittedGamma))
          velocityOffsets.set(current.rvSource,fittedGamma);
        if(current.expanded)recordModel();
        $('plot-placeholder').hidden=true;$('fit-button').disabled=isHot(state.parameters)||fitBandMismatch();updateExportButtons();
        let text=`${data.result.quality==='refined'?'Refined':'Preview'} model · ${data.result.phases.length} phases · ${data.result.seconds.toFixed(1)} s`;
        if(data.result.hot_atmosphere)text=`Exact PHOEBE · ${selectedBand()!=='Johnson:V'?data.result.passband+' · ':''}${data.result.hot_atmosphere} · ${data.result.phases.length} phases`;
        if(!data.result.hot_atmosphere && selectedBand()!=='Johnson:V')text='Exact PHOEBE · '+bandLabel(selectedBand())+' · '+data.result.phases.length+' phases';
        if(data.result.surface_workers>1)text+= ' · '+data.result.surface_workers+' workers';
        if(data.result.source==='reused_geometry')text=`Exact PHOEBE · ${data.result.phases.length} phases · updated observation comparison`;
        if(data.result.source==='stored_exact')text=`Exact PHOEBE · ${data.result.phases.length} phases · saved reference for these settings`;
        if(data.result.source==='ou5_reference')text='Saved PHOEBE model · '+bandLabel(selectedBand())+' · 5,201 phases';
        if(data.result.fit) {text=`${data.result.fit.joint?'Joint fit complete':'Local fit complete'} · ${data.result.fit.objective_phases}-phase search · ${data.result.phases.length}-point curve · ${data.result.fit.evaluations} model evaluations · ${data.result.seconds.toFixed(1)} s`;toast(data.result.fit.converged?'Local fit completed. Inspect the residuals before accepting the model.':'The short fit reached its stopping limit. Inspect the residuals and starting values.');}
        if(data.result.mesh_target)text+=' · mesh '+data.result.mesh_target.toLocaleString('en-US');
        status(text);drawPlots();updateStats();
        scheduleOrbitSurface();
      }
      if(state.queued) {state.queued=false;requestModel('compute');}
      else if(current.stopped && current.revision===state.revision)status('Refinement stopped · change a parameter to recalculate');
      return;
    }
    if(data.type==='error') {
      const failed=state.current;
      const outdated=failed.revision!==state.revision;
      const atmosphereRefused=failed.type==='compute' && /atmosphere (?:table|extrapolation)|extrapolation_max_frac/i.test(data.error);
      state.current=null;
      if(failed.expanded&&!outdated&&failed.previousResult?.revision===state.revision) {
        state.result=failed.previousResult;
        previousExact=state.result;
      }
      setBusy(false);
      if(state.queued) {state.queued=false;requestModel('compute');return;}
      if(outdated)return;
      if(failed.expanded){
        if(currentExact())labelCurve('Previous PHOEBE curve · fit did not complete');
        updateExportButtons();updateStats();drawPlots();
        status(cleanError(data.error),'error');toast(cleanError(data.error));
        return;
      }
      if(atmosphereRefused)atmosphereRefusalRevision=state.revision;
      if(atmosphereRefused && isHot(state.parameters)){
        const key=supportKey(state.dataset,state.parameters);
        if(selectedBand()==='Johnson:V' && key)hotNativeHistory.set(key,false);
        exactPartial=null;dragView=null;liveTiming=null;timingRevision=-1;
        if(state.result?.revision===state.revision)state.result=null;
        clearDisplay();labelCurve('Native atmosphere refused these settings');
        updateExportButtons();updateStats();drawPlots();
      }
      else if(atmosphereRefused) {
        if(previousExact && previousExact===exactPartial)previousExact=latestCompleted;
        exactPartial=null;
        $('preview-agreement').hidden=true;
        redrawPreview();
      }
      else if(dragView?.blackbodyGuide)labelCurve(dragView.longContact ? previewLabel()+' · native atmosphere failed' : 'Red · blackbody guide only · native atmosphere calculation failed');
      else if(dragView?.exploratory)labelCurve((dragView.omitted?.length ? 'Spherical estimate · '+dragView.omitted.join(' and ')+' omitted' : 'Exploratory only')+' · exact PHOEBE calculation failed');
      if(secondaryOverflows(state.parameters))labelCurve(nearLimitLabel(state.parameters));
      else if(!dragView && matchesCurrentBand(previousExact) && !(isHot(state.parameters)&&atmosphereRefused))labelCurve('Previous PHOEBE curve · current calculation failed');
      if(/out of memory|memory access out of bounds|wasm trap|aborted\(/i.test(data.error)) {
        engineFailed=true;state.ready=false;$('engine-banner').hidden=false;$('engine-retry').hidden=false;
        $('engine-title').textContent='The numerical engine needs to restart';$('engine-detail').textContent=cleanError(data.error);
      }
      if(selectedBand()!=='Johnson:V' || state.dataset?.integration_seconds || ou5Band(state.dataset)){
        nativeFailureRevision=state.revision;
        exactPartial=null;liveTiming=null;timingRevision=-1;
        if(atmosphereRefused)dragView=null;
        const message='Native '+bandLabel(selectedBand())+' unavailable';
        labelCurve(dragView?previewLabel()+' · '+message:message);
        $('preview-agreement').hidden=true;
        $('passband-help').textContent=message+' for these settings.';
        updateExportButtons();updateStats();drawPlots();
      }
      status(cleanError(data.error),'error');toast(cleanError(data.error));
      if(!state.result){$('plot-placeholder').hidden=true;drawPlots();}
      scheduleOrbitSurface();
    }
  };
  state.worker.onerror=(e)=>{if(worker!==state.worker)return;engineFailed=true;state.ready=false;status(e.message||'The browser worker stopped.','error');setBusy(false);$('engine-title').textContent='The browser engine stopped';$('engine-detail').textContent=e.message||'Restart the engine to continue.';$('engine-retry').hidden=false;$('engine-banner').hidden=false;};
  state.worker.postMessage({type:'initialize'});
}

function requestModel(type='compute',fit=[],expanded={}) {
  clearTimeout(computeTimer);
  if(examplesOnly()){labelCurve(unavailableReason());if(bandUnavailable()&&!observationsOnly()){status(unavailableReason());return;}status(state.dataset?.saved_starter?'Saved PHOEBE starter · not a live fit.':'Published observations only.','ready');return;}
  if(fitBandMismatch() && type!=='compute'){toast('Choose the observed filter before fitting.');return;}
  if(isHot(state.parameters) && type!=='compute'){toast('Hot-primary mode uses manual forward models.');return;}
  const invalid=unphysicalReason();
  if(invalid){state.current=null;state.queued=false;setBusy(false);clearDisplay();$('plot-placeholder').hidden=true;labelCurve(invalid);status(invalid,'error');drawPlots();updateStats();return;}
  if(type==='compute'&&pointerHeld){state.queued=true;return;}
  if(!state.dataset)return;
  if(type==='compute' && restoreExact())return;
  if(!state.ready){if(engineFailed)startEngine();return;}
  if(state.busy){state.queued=true;return;}
  const priorResult=type==='fit'&&expanded.datasets?currentExact():null;
  state.result=null;exactPartial=null;
  if(type==='fit'){previousReference=latestFit||latestCompleted;clearDisplay();liveTiming=null;timingRevision=-1;}
  else if(!dragView) refreshPreview();
  if(type==='fit' && previousExact)labelCurve('Previous PHOEBE curve · fitting');
  updateExportButtons();updateStats();drawPlots();
  const id=++state.request;
  const plotCount=type==='fit' ? 513 : plotPhases();
  state.current={id,revision:state.revision,type,plotCount,mode:modeOf(state.parameters),tides:state.parameters.distortion,heating:state.parameters.irradiation,expanded:!!expanded.datasets,previousResult:priorResult,
    rvSource:expanded.rv_datasets?.length?activeVelocity(state.dataset):null};state.queued=false;setBusy(true,type==='fit');
  const location=colabNativeMode?'in Colab’s native Python runtime':'in this browser';
  status(type==='fit'?`Fitting selected parameters ${location}…`:`Computing ${state.quality} model ${location}…`,'busy');
  clearInterval(elapsedTimer);
  if(type==='compute' && (state.current.mode!=='detached' || state.current.tides || state.current.heating)){
    const started=performance.now(), revision=state.revision;
    elapsedTimer=setInterval(()=>{
      if(state.current?.id!==id || state.revision!==revision){clearInterval(elapsedTimer);return;}
      const seconds=Math.floor((performance.now()-started)/1000);
      if(colabNativeMode)status(`Exact surface physics · native PHOEBE running · ${seconds} s elapsed`,'busy');
      else {
        const stage=exactPartial ? `${exactPartial.phases.length} of ${plotCount} phases` : 'calculating first 5 phases';
        status('Exact surface physics · '+stage+' · '+seconds+' s','busy');
      }
    },1000);
  }
  state.worker.postMessage({type,id,progressive:true,payload:{parameters:{...state.parameters},dataset:state.dataset,quality:state.quality,mesh_target:meshOverride(),plot_phases:plotCount,workers:selectedBand()!=='Johnson:V'?1:Number($('surface-workers').value),fit_phases:Number($('fit-phases').value),fit,...expanded}});
}

// Keep the saved fit's brightness offset; put it on the same median flux
// scale as the observations without doing any new calibration or refit.
function savedStarter() {
  const d=state.dataset, curve=d?.saved_starter;
  if(!curve || !plotSettings.savedStarter || currentExact() || selectedBand()!==curve.passband)return null;
  if(!examplesOnly() && (!pairedBandPreset(d) || !twoBlackbodies() || Object.entries(d.starting_parameters??{}).some(([key,value])=>state.parameters[key]!==value)))return null;
  if(state.parameters.period!==d.period || state.parameters.epoch!==d.epoch)return null;
  const mag=median(d.y), toFlux=m=>10**(-.4*(m-mag));
  const norm=median(d.y.map(toFlux));
  return {phases:curve.phase,model:curve.magnitude.map(m=>toFlux(m)/norm)};
}

function normalizedData() {
  if(!state.dataset)return {phase:[],flux:[],sigma:null};
  const d=state.dataset;let y=[...d.y],sigma=d.sigma?[...d.sigma]:null;
  if(d.y_kind==='magnitude') {const center=median(y);y=y.map(v=>10**(-.4*(v-center)));if(sigma)sigma=sigma.map((s,i)=>.4*Math.log(10)*y[i]*s);}
  const norm=median(y);y=y.map(v=>v/norm);if(sigma)sigma=sigma.map(v=>v/norm);
  const rows=d.x.map((x,i)=>({i,x:wrapPhase(d.x_kind==='time'?(x-state.parameters.epoch)/state.parameters.period:x),y:y[i],s:sigma?.[i]})).sort((a,b)=>a.x-b.x);
  return {phase:rows.map(r=>r.x),flux:rows.map(r=>r.y),sigma:sigma?rows.map(r=>r.s):null,
    ...(ou5Band(d)?{exposures:rows.map(r=>d.exposure_seconds[r.i]),magSigma:rows.map(r=>d.sigma[r.i])}:{})};
}

function drawTimeSeries() {
  const data=state.dataset;
  if(data?.x_kind!=='time')return;
  const canvas=$('time-curve'), rect=canvas.getBoundingClientRect();
  if(!rect.width || !rect.height)return;
  const ctx=canvas.getContext('2d'), dpr=window.devicePixelRatio||1;
  canvas.width=rect.width*dpr;canvas.height=rect.height*dpr;ctx.scale(dpr,dpr);
  const left=49,right=rect.width-18,top=12,bottom=rect.height-25;
  const start=Math.min(...data.x), end=Math.max(...data.x);
  const lo=Math.min(...data.y), hi=Math.max(...data.y);
  const span=end-start || 1, height=hi-lo || 1;
  const px=t=>left+(t-start)/span*(right-left);
  const py=y=>data.y_kind==='magnitude' ? top+(y-lo)/height*(bottom-top) : bottom-(y-lo)/height*(bottom-top);
  ctx.font='10px system-ui, sans-serif';ctx.fillStyle='#696578';
  ctx.textAlign='right';
  for(const y of [lo,hi])ctx.fillText(y.toFixed(3),left-6,py(y)+3);
  ctx.textAlign='center';
  for(let i=0;i<=4;i++)ctx.fillText((span*i/4).toFixed(1),px(start+span*i/4),bottom+16);
  const {period,epoch}=state.parameters;
  const first=Math.ceil((start-epoch)/period), last=Math.floor((end-epoch)/period);
  if(last-first<80) {
    ctx.strokeStyle='#88809d';ctx.setLineDash([3,4]);ctx.beginPath();
    for(let cycle=first;cycle<=last;cycle++){
      const x=px(epoch+cycle*period);ctx.moveTo(x,top);ctx.lineTo(x,bottom);
    }
    ctx.stroke();
  }
  ctx.fillStyle='#656782';
  data.x.forEach((t,i)=>ctx.fillRect(px(t)-.9,py(data.y[i])-.9,1.8,1.8));
}

const paintVelocityPlot=bindVelocityPlot($('rv-panel'));
const velocityOffsets=new WeakMap();
const activeVelocity=data=>data===state.dataset?(jointFit?.velocityObservations()??data?.radial_velocity):data?.radial_velocity;
const displayGamma=observations=>observations?(velocityOffsets.get(observations)??observations.gamma??0):0;
function velocityDisplay(data){
  const observations=activeVelocity(data);
  return {observations,gamma:displayGamma(observations)};
}
const drawVelocityPlot=(params,data,rescale=false)=>paintVelocityPlot(params,data,rescale,
  phaseStart(plotSettings.shiftedPhase),null,velocityDisplay(data));
function savedObservationDataset(){
  const d=state.dataset,observations=activeVelocity(d);
  if(!observations)return d;
  // Preserve the guide offset in the compatible existing RV JSON field without modifying source data.
  return {...d,radial_velocity:{...observations,gamma:displayGamma(observations)}};
}
function reportPhasePlots(){
  // Same virtual width and axis insets for all three snapshots. Print styles
  // give each image the same physical width and only expand the light curve.
  const images={};
  for(const [id,height] of [['light-curve',396],['residual-curve',116],['rv-curve',212]]){
    const canvas=document.createElement('canvas'), dimensions={width:760,height,dpr:2};
    if(id==='rv-curve')paintVelocityPlot(state.parameters,state.dataset,false,
      phaseStart(plotSettings.shiftedPhase),{canvas,...dimensions},velocityDisplay(state.dataset));
    else drawChart(canvas,id==='residual-curve',dimensions);
    images[id]=canvas.toDataURL('image/png');
  }
  return images;
}

function updateMeshAdvice() {
  const fixed=!!ou5Band(state.dataset), mesh=$('light-mesh');
  mesh.disabled=state.fitting||fixed;
  const label=fixed?'Calibrated':('Preset · '+nativeTarget(state.parameters,state.quality,null).toLocaleString('en-US'));
  if(mesh.options[0].textContent!==label)mesh.options[0].textContent=label;
  if(fixed)mesh.value='';
  const advice=state.dataset && !fixed && !examplesOnly() && !unphysicalReason() &&
    meshAdvice(state.parameters,nativeMesh(),plotPhases());
  const banner=$('mesh-advice'), shortcut=$('mesh-advice-shortcut');
  banner.hidden=shortcut.hidden=!advice;
  if(advice)banner.dataset.wasShown='';
  $('refine-mesh').disabled=state.fitting;
  if(!advice)return;
  const caution=state.parameters.distortion && state.parameters.irradiation
    ? ' Verify the dip natively. Irradiated Roche models can retain preview errors even at high resolution.'
    : ' Compare successive resolutions before fitting.';
  const lines={'mesh-title':advice.title,'mesh-advice-shortcut':advice.title,'mesh-note':advice.effect+caution+' Higher resolution takes longer.','refine-mesh':advice.action};
  for(const [id,text] of Object.entries(lines))if($(id).textContent!==text)$(id).textContent=text;
}
function updateGeometryCaution() {
  const issue=state.dataset && geometryPhysicalIssue(state.parameters);
  const panel=$('geometry-caution');
  panel.hidden=!issue;
  if(!issue)return;
  for(const key of ['title','detail','action']){
    const text=$('geometry-caution-'+key);
    if(text.textContent!==issue[key])text.textContent=issue[key];
  }
}
function currentOrbitMesh(){
  return orbitSurface.geometryKey===surfaceGeometryKey(state.parameters)?orbitSurface.mesh:null;
}
function currentOrbitSummary(){
  if(!state.dataset)return null;
  const summary=orbitSummary(state.parameters,currentOrbitMesh(),!!unphysicalReason()||examplesOnly());
  const result=currentExact();
  if(!summary||!result?.fit?.joint||!result.radial_velocity?.length)return summary;
  const fittedMass=result.fit.parameters?.includes('primary_mass');
  return {...summary,
    rows:summary.rows.map(row=>fittedMass?{...row,role:row.role.replace('From entered mass scale','From joint fit mass scale').replace('Entered mass scale','Joint fit parameter')}:row),
    note:fittedMass?'Radial velocities contributed to the joint fit of the primary mass and orbital scale.':
      'Radial velocities contributed to this joint fit. The primary mass was held fixed.'};
}
let orbitSummaryKey='';
function renderOrbitSummary(){
  const data=currentOrbitSummary(), key=JSON.stringify(data);
  if(key===orbitSummaryKey)return;
  orbitSummaryKey=key; $('orbit-summary').hidden=!data;
  if(!data)return;
  const terms=data.rows.flatMap(({name,value,role})=>{
    const dt=document.createElement('dt'),dd=document.createElement('dd');
    dt.textContent=name; dd.textContent=value; dd.title=role;
    return [dt,dd];
  });
  $('orbit-summary-values').replaceChildren(...terms);
  $('orbit-summary-note').textContent=data.note;
}
const showFittedSeries=bindFittedSeriesViewer({panel:$('joint-series-inspector'),bandLabel,getPhaseStart:()=>phaseStart(plotSettings.shiftedPhase)});
function drawPlots() {showFittedSeries(currentExact());renderOrbitSummary();updateGeometryCaution();updateMeshAdvice();drawVelocityPlot(state.parameters,state.dataset);drawTimeSeries();drawChart($('light-curve'),false);drawChart($('residual-curve'),true);drawOrbitViewer();}
// Same fractional scale used in the LFHCal signed-log calibration residual plots.
const residualScale=1e-4;
let linearResidualLimit=null;
const linearResidualFloor=.0005;
function residualLimit(values) {
  let extent=linearResidualFloor;
  for(const value of values)if(Number.isFinite(value))extent=Math.max(extent,Math.abs(value));
  return 1.2*extent;
}
const residualLimitLabel=limit=>Number(limit.toPrecision(3)).toString();
function currentResidualComparison() {
  return state.result?.revision===state.revision ? state.result.comparison : null;
}
function signedLogFraction(fraction){
  return Math.sign(fraction)*Math.log1p(Math.abs(fraction)/residualScale)/Math.LN10;
}

function plottedResiduals(comparison,signedLog){
  const residuals=comparison?.residual || [];
  if(!signedLog)return residuals;
  return residuals.map((delta,i)=>{
    const model=comparison.model_at_data?.[i] ?? (comparison.flux[i]-delta);
    return model>0 && Number.isFinite(model) ? signedLogFraction(delta/model) : NaN;
  });
}

function signedResidualTicks(limit,height){
  const ticks=[{value:0,label:'0%'}];
  // Label the axis in fractional percentages. Keep a readable space between
  // decade labels on narrow or short displays, including the central zero.
  let last=Infinity;
  for(let power=Math.ceil(limit);power>=0;power--){
    const fraction=residualScale*10**power,value=signedLogFraction(fraction);
    if(value>limit || Math.min(last-value,value)*height/(2*limit)<12)continue;
    const label=(fraction*100).toLocaleString('en-US',{maximumFractionDigits:2})+'%';
    ticks.push({value,label:'+'+label},{value:-value,label:'−'+label});
    last=value;
  }
  return ticks;
}
function drawChart(canvas,residual,dimensions=null) {
  const signedLog=residual && plotSettings.signedLog;
  if(residual&&!dimensions){
    canvas.classList.toggle('signed-log',signedLog);
    const currentResiduals=currentResidualComparison()?.residual;
    const hasCurrent=currentResiduals?.some(Number.isFinite)??false;
    if(linearResidualLimit===null && hasCurrent)linearResidualLimit=residualLimit(currentResiduals);
    $('residual-rescale').hidden=signedLog;
    $('residual-rescale').disabled=!hasCurrent;
    $('residual-overflow').hidden=true;
    $('residual-scale').textContent=signedLog ? '· (observed − model) / model · signed log'
      : '· observed − model'+(linearResidualLimit===null?'':' · fixed ±'+residualLimitLabel(linearResidualLimit));
    canvas.setAttribute('aria-label',signedLog
      ? 'Fractional observed minus model residuals versus orbital phase on a signed-log scale, labeled as percentages'
      : 'Observed minus modeled flux versus orbital phase, with halos on preview residuals');
  }
  const rect=dimensions??canvas.getBoundingClientRect();if(!rect.width||!rect.height)return;
  const dpr=dimensions?.dpr??Math.min(window.devicePixelRatio||1,2);canvas.width=rect.width*dpr;canvas.height=rect.height*dpr;
  const ctx=canvas.getContext('2d');ctx.scale(dpr,dpr);
  const w=rect.width,h=rect.height,L=phasePlotPadding.left,R=phasePlotPadding.right,T=residual?8:20,B=residual?23:26,iw=w-L-R,ih=h-T-B;
  const current=state.result?.revision===state.revision ? state.result : null;
  const showPrior=plotSettings.previous && (!previousReference || previousReference===liveTiming?.source);
  const showTiming=timingRevision===state.revision && (!liveTiming?.prior || showPrior);
  const live=!current && showTiming ? liveTiming : null;
  const partial=exactPartial?.revision===state.revision ? exactPartial : null;
  const visible=partial || (dragView ? null : current||live);
  const faintPreview=dragView;
  const comparison=visible?.comparison||faintPreview?.comparison||normalizedData();
  const previewPoints=faintPreview?.comparison;
  if(residual) {
    const sources=[];
    if(previewPoints) sources.push('Preview halo');
    if(partial) sources.push('PHOEBE · '+partial.phases.length+' phases');
    else if(current) sources.push('PHOEBE');
    else if(visible?.label) sources.push(visible.label);
    if(!dimensions)$('residual-summary').textContent=sources.length ? sources.join(' + ')+' · '+comparison.phase.length+' observations' : '—';
  }
  const reference=!unphysicalReason() && !current && plotSettings.previous && matchesCurrentBand(previousReference) && previousReference!==visible?.source && previousReference.model!==visible?.model ? previousReference : null;
  if (!residual&&!dimensions) {
    const key=$('previous-curve-key');
    const prior=reference || visible?.source;
    key.hidden=!prior;
    if(prior)key.lastChild.textContent=prior.fit ? 'Previous fit' : 'Previous model';
  }
  const ys=residual ? plottedResiduals(visible?.comparison,signedLog) : comparison.flux;
  const previewY=residual ? plottedResiduals(previewPoints,signedLog) : [];
  const starter=residual?null:savedStarter();
  if(!residual && !dimensions){
    const key=$('saved-starter-key');
    key.hidden=!starter;
    if(starter)key.lastChild.textContent='Saved PHOEBE starter · '+state.dataset.saved_starter.passband;
  }
  const model=residual?[]:[...(starter?.model||[]),...(visible?.model||[]),...(faintPreview?.model||[]),...(reference?.model||[])];
  let min,max;
  if(residual){
    if(signedLog){
      const extent=Math.max(signedLogFraction(residualScale),
        ...ys.filter(Number.isFinite).map(Math.abs),...previewY.filter(Number.isFinite).map(Math.abs));
      max=1.2*extent;
    }else{
      max=linearResidualLimit??residualLimit([...ys,...previewY]);
      if(!dimensions && linearResidualLimit!==null){
        const count=values=>values.filter(value=>Number.isFinite(value)&&Math.abs(value)>max).length;
        const out=count(ys),previewOut=count(previewY);
        const notes=[out?out+' outside scale':'',previewOut?previewOut+' preview outside scale':''].filter(Boolean);
        const badge=$('residual-overflow');
        badge.textContent=notes.join(' · ');
        badge.hidden=!notes.length;
      }
    }
    min=-max;
  }
  else{const all=[...ys,...model];min=all.length?Math.min(...all):.65;max=all.length?Math.max(...all):1.05;const gap=Math.max(.03,(max-min)*.15);min-=gap;max+=gap;}
  const start=phaseStart(plotSettings.shiftedPhase);
  const px=x=>L+(x-start)*iw, phaseX=x=>px(displayedPhase(x,start)),py=y=>T+(max-y)/(max-min)*ih;
  ctx.clearRect(0,0,w,h);ctx.font='10px system-ui, sans-serif';ctx.lineWidth=1;
  const divisions=residual?2:4;
  const ticks=signedLog?signedResidualTicks(max,ih):Array.from({length:divisions+1},(_,i)=>{
    const value=min+(max-min)*i/divisions;
    return {value,label:value.toFixed(residual?(max<.01?4:3):2)};
  });
  for(const {value,label} of ticks) {
    const pos=py(value);
    ctx.strokeStyle='#afacb6';ctx.setLineDash([]);ctx.beginPath();ctx.moveTo(L,pos);ctx.lineTo(w-R,pos);ctx.stroke();
    ctx.fillStyle='#9a96a3';ctx.textAlign='right';ctx.fillText(label,L-9,pos+3);
  }
  for(const x of phaseTicks(start)) {
    ctx.strokeStyle='#afacb6';ctx.setLineDash([3,4]);ctx.beginPath();ctx.moveTo(px(x),T);ctx.lineTo(px(x),h-B);ctx.stroke();
    ctx.fillStyle='#696578';ctx.textAlign='center';ctx.fillText(phaseLabel(x),px(x),h-6);
  }
  if(residual){ctx.strokeStyle='#787286';ctx.setLineDash([4,4]);ctx.beginPath();ctx.moveTo(L,py(0));ctx.lineTo(w-R,py(0));ctx.stroke();}
  else{ctx.save();ctx.translate(12,T+ih/2);ctx.rotate(-Math.PI/2);ctx.fillStyle='#8c8796';ctx.textAlign='center';ctx.fillText('Normalized flux',0,0);ctx.restore();}
  ctx.save();ctx.beginPath();ctx.rect(L,T,iw,ih);ctx.clip();ctx.setLineDash([]);
  if(residual && previewPoints) {
    const color=previewTier(faintPreview)==='good'?'36,138,90':previewTier(faintPreview)==='outside'?'196,61,61':'195,155,11';
    // A translucent outer disc distinguishes the preview under incoming PHOEBE points.
    for(const [radius,alpha] of [[4.2,.12],[1.8,.43]]) {
      ctx.fillStyle='rgba('+color+','+alpha+')';
      ctx.beginPath();
      for(let i=0;i<previewPoints.phase.length;i++){
        if(!Number.isFinite(previewY[i]))continue;
        const x=phaseX(previewPoints.phase[i]), y=py(previewY[i]);
        ctx.moveTo(x+radius,y);ctx.arc(x,y,radius,0,2*Math.PI);
      }
      ctx.fill();
    }
  }
  const xs=comparison.phase||[];
  for(let i=0;i<ys.length;i++) {
    if(!Number.isFinite(ys[i]))continue;
    const x=phaseX(xs[i]),y=py(ys[i]);
    if(!residual&&comparison.sigma?.[i]) {ctx.strokeStyle='#bbc0d25a';ctx.lineWidth=.8;ctx.beginPath();ctx.moveTo(x,py(ys[i]-comparison.sigma[i]));ctx.lineTo(x,py(ys[i]+comparison.sigma[i]));ctx.stroke();}
    ctx.fillStyle=residual?(visible?.prior?'#888494':'#6e5ba9c9'):'#737b969c';
    ctx.beginPath();
    if(residual && !signedLog && Math.abs(ys[i])>max){
      const edge=ys[i]>0?T:h-B, inward=ys[i]>0?5:-5;
      ctx.moveTo(x,edge+1*Math.sign(inward));ctx.lineTo(x-3,edge+inward);ctx.lineTo(x+3,edge+inward);ctx.closePath();
    }else ctx.arc(x,y,residual?1.7:2,0,Math.PI*2);
    ctx.fill();
  }
  if(!residual) {
    for (const curve of [faintPreview,reference,visible,starter]) {
      if (!curve) continue;
      const faint=curve===faintPreview;
      const dashed=curve===reference || curve.prior;
      ctx.save();
      ctx.strokeStyle=dashed ? '#27716e' : faint ? previewColor(curve) : '#6a59da';
      ctx.lineWidth=faint ? 12 : dashed ? 1.8 : 2.2;
      if(faint) {
        ctx.globalAlpha=.30;
        ctx.lineJoin='round';
        ctx.lineCap='round';
        if('filter' in ctx) ctx.filter=`blur(${2*dpr}px)`;
      }
      // Confidence changes the preview color. Only the prior model uses a dash.
      ctx.setLineDash(dashed ? [6,4] : []);ctx.beginPath();
      tracePhaseCurve(ctx,curve.phases,curve.model,px,py,start);
      ctx.stroke();ctx.restore();
    }
  }
  ctx.restore();canvas.chart={L,R,T,B,px,phaseX,start,py,min,max,w,h,data:comparison,starter};
}

function updateStats() {
  const current=state.result?.revision===state.revision ? state.result : null;
  const live=timingRevision===state.revision ? liveTiming : null;
  const c=current?.comparison;$('rms-stat').textContent=c?c.rms.toFixed(4):'—';$('chi-stat').textContent=c?.reduced_chi2!=null?c.reduced_chi2.toFixed(2):'—';
  const wfc=c?.weighted_rms_mag;
  $('chi-note').textContent=Number.isFinite(wfc)?'Weighted RMS '+wfc.toFixed(5)+' mag':!current && live?'Waiting for completed PHOEBE result':current?.fit?.joint?'Main light curve only · see Fit results':c?.reduced_chi2!=null?'Uses measurement errors':'Add errors to estimate χ²';
}

function installDataset(dataset,parameters=null,session=null) {
  validateDataset(dataset);
  sessionRadiusSpec=sessionRadiusCalibration(session?.radiusPreview);
  predictSessionRadius=sessionRadiusSpec && makeSemiRadiusPredictor(sessionRadiusSpec);
  $('rv-error').textContent='';exampleRequest++;clearDisplay();exactPartial=null;previousExact=null;latestCompleted=null;latestFit=null;previousReference=null;exactHistory.clear();state.dataset=dataset;linearResidualLimit=null;jointFit?.reset();
  const mode=modeOf(parameters??state.parameters);
  const donor=(parameters??state.parameters).donor;
  const baseline = session?.restore ? session.baseline : parameters;
  // Keep fine meshes local to the system. An unrelated heated example can
  // take much longer to compute at a high triangle count.
  if(!session?.restore)$('light-mesh').value=dataset.provenance?.setting==='dev-012-shallow'?'1000':'';
  const observed = dataset.observed_passband;
  const defaultBand = dataset.live_blackbody_passband ??
    (MODEL_BANDS.includes(observed) && (colabNativeMode || observed==='Johnson:V') ? observed : null);
  const baselinePreset = defaultBand ? {model_passband:defaultBand,
    ...(pairedBandPreset(dataset)?{companion_atmosphere:'blackbody'}:{}),...baseline} : baseline;
  state.fileDefaults=Object.freeze(fileDefaults(DEFAULTS,dataset,mode,donor,baselinePreset));
  state.parameters=session?.restore ? {...state.fileDefaults,...parameters} : {...state.fileDefaults};
  hotSettingsSnapshot=null;standardStellarSettings=null;
  for(const key of Object.keys(modeSnapshots))modeSnapshots[key]=null;
  modeSnapshots[modeOf(state.parameters)]={...state.parameters};
  $('time-panel').hidden=dataset.x_kind!=='time';
  if(dataset.x_kind==='time'){
    const origin=Math.min(...dataset.x);
    $('time-origin').textContent='Days since '+origin.toFixed(5)+(dataset.time_system?' ('+dataset.time_system+')':'')+
      ' · '+(dataset.y_kind==='magnitude'?'magnitude':'flux')+' · dashed guides mark phase zero';
  }
  modelHistory.length=0;historyIndex=-1;recordModel();
  for(const [key,options] of Object.entries(zoomOptions))
    $(key+'-span').value=options.wide?options.fineSpan:'full';
  $('period-span').value=dataset.x_kind==='time'?'0.001':'full';
  Object.keys(zoomOptions).forEach(centerSlider);
  state.result=null;state.revision++;updateControlValues();updateStats();drawPlots();
  $('dataset-name').textContent=dataset.name||'Uploaded observations';
  const origin=dataset.synthetic?(dataset.provenance?'Synthetic PHOEBE':'Synthetic observations'):
    dataset.provenance?.catalog==='Kepler Eclipsing Binary Catalog, third revision'?'Kepler observations':
    dataset.provenance?'Observations':'Your observations';
  $('dataset-description').textContent=origin+' · '+dataset.x.length+' points · '+
    (typeof dataset.description==='string' && dataset.description.trim()?dataset.description:
      dataset.y_kind==='magnitude'?'magnitudes converted to flux':'normalized flux');
  $('dataset-details-button').disabled=false;
  $('saved-starter-setting').hidden=!dataset.saved_starter;
  loadActivePreview();
  $('fit-button').disabled=true;updateExportButtons();refreshPreview();
  if(examplesOnly()){$('plot-placeholder').hidden=true;labelCurve(unavailableReason());drawPlots();}
  requestModel('compute');
}

function validateDataset(d) {
  if(!d||!Array.isArray(d.x)||!Array.isArray(d.y)||d.x.length!==d.y.length||d.x.length<8||d.x.length>5000)throw Error('Choose between 8 and 5,000 observations with matching coordinates and brightness values.');
  if(d.radial_velocity){
    validateVelocity(d.radial_velocity);
    if(d.x_kind==='phase' && d.radial_velocity.axis==='time' && d.radial_velocity.use_shared_ephemeris!==true &&
       !(Number.isFinite(d.radial_velocity.reference_epoch) && Number.isFinite(d.radial_velocity.reference_period) && d.radial_velocity.reference_period>0))
      throw Error('Time-based radial velocities need the folding ephemeris for this phase-only light curve.');
  }
  if(!['time','phase'].includes(d.x_kind)||!['flux','magnitude'].includes(d.y_kind))throw Error('Choose the coordinate and brightness formats.');
  if(!d.x.every(Number.isFinite)||!d.y.every(Number.isFinite))throw Error('Some selected data values are missing or non-numeric.');
  if(d.y_kind==='flux'&&d.y.some(v=>v<=0))throw Error('Flux values must be greater than zero.');
  if(d.integration_seconds!=null&&(!Number.isFinite(d.integration_seconds)||d.integration_seconds<0))throw Error('Exposure time must be nonnegative.');
  if(d.third_light_fraction!=null&&(!Number.isFinite(d.third_light_fraction)||d.third_light_fraction<0||d.third_light_fraction>=1))throw Error('Third light must be between zero and less than one.');
  if(d.exposure_seconds!=null&&(!Array.isArray(d.exposure_seconds)||d.exposure_seconds.length!==d.x.length||
    d.exposure_seconds.some(v=>!Number.isFinite(v)||v<0)))throw Error('Exposure durations must match the observations and be nonnegative.');
  if(ou5Band(d) && (!Array.isArray(d.exposure_seconds) || d.exposure_seconds.length!==d.x.length ||
     d.exposure_seconds.some(t=>!Number.isFinite(t)||t<=0)))throw Error('Missing Ou 5 exposure times. Reload the WFC example.');
  if(d.saved_starter){
    const c=d.saved_starter;
    if((d.model_disabled!==true && !pairedBandPreset(d)) || d.y_kind!=='magnitude' || d.x_kind!=='time' ||
       !['OGLE-IV:I','GaiaDR3:G'].includes(c.passband) ||
       !Array.isArray(c.phase) || !Array.isArray(c.magnitude) ||
       c.phase.length!==c.magnitude.length || c.phase.length<3 || c.phase.length>1025 ||
       c.phase[0]!==-.5 || c.phase.at(-1)!==.5 ||
       !c.phase.every((x,i)=>Number.isFinite(x)&&(!i||x>c.phase[i-1])) ||
       !c.magnitude.every(m=>Number.isFinite(m)&&Math.abs(m)<100))
      throw Error('Invalid saved PHOEBE starter curve.');
  }
  if(d.sigma&&(!Array.isArray(d.sigma)||d.sigma.length!==d.x.length||d.sigma.some(v=>!Number.isFinite(v)||v<=0)))throw Error('Uncertainties must be finite and greater than zero.');
  if(d.x_kind==='time'&&(!Number.isFinite(d.period)||d.period<=0||!Number.isFinite(d.epoch)))throw Error('Time-series data need a positive period and a finite epoch, both in days.');
}

function parseText(text) {
  const rawLines=text.replace(/^\uFEFF/,'').split(/\r?\n/);
  const comments=rawLines.filter(line=>/^\s*#/.test(line)).map(line=>line.replace(/^\s*# ?/,'')).join('\n');
  const lines=rawLines.map((s,i)=>({text:s.trim(),line:i+1})).filter(s=>s.text&&!s.text.startsWith('#'));
  if(lines.length<2)throw Error('The file does not contain enough rows.');
  const delimiter=lines[0].text.includes(',')?',':lines[0].text.includes('\t')?'\t':lines[0].text.includes(';')?';':null;
  function split(line) {
    if(!delimiter)return line.split(/\s+/);
    const cells=[];let cell='',quote=false;
    for(let i=0;i<line.length;i++) {const c=line[i];if(c==='"'){if(quote&&line[i+1]==='"'){cell+='"';i++;}else quote=!quote;}else if(c===delimiter&&!quote){cells.push(cell.trim());cell='';}else cell+=c;}
    if(quote)throw Error('A quoted field is not closed.');cells.push(cell.trim());return cells;
  }
  const first=split(lines[0].text),numeric=(s)=>s!==''&&Number.isFinite(Number(s));
  const header=first.slice(0,2).some(s=>!numeric(s));
  const headers=header?first:first.map((_,i)=>`Column ${i+1}`);
  const rows=lines.slice(header?1:0).map(s=>({cells:split(s.text),line:s.line}));
  if(headers.length<2)throw Error('The file needs at least two columns.');
  return {headers,rows,comments};
}

function prepareImport(parsed,name) {
  parsedFile={...parsed,name};
  for(const [id,extra] of [['x-column',false],['y-column',false],['sigma-column',true]]) {
    const select=$(id);select.replaceChildren();if(extra)select.add(new Option('No uncertainty column','none'));
    parsed.headers.forEach((h,i)=>select.add(new Option(h,String(i))));
  }
  $('import-passband').value='';
  $('import-instrument').hidden=!colabNativeMode;
  $('import-integration-seconds').value='0';$('import-third-light').value='0';
  const exposures=$('import-exposure-column');
  exposures.replaceChildren(new Option('No duration column','none'),...parsed.headers.map((h,i)=>new Option(h,i)));
  const ex=parsed.headers.findIndex(h=>/^(exposure[ _-]?seconds|integration[ _-]?seconds|exptime)$/i.test(h.trim()));
  exposures.value=ex>=0?String(ex):'none';
  $('x-column').value='0';$('y-column').value='1';$('sigma-column').value=parsed.headers.length>=3&&ex!==2?'2':'none';
  const first=Number(parsed.rows[0]?.cells[0]);$('x-kind').value=/phase/i.test(parsed.headers[0])||Math.abs(first)<=2?'phase':'time';
  $('y-kind').value=/mag/i.test(parsed.headers[1])?'magnitude':'flux';
  $('import-period').value=DEFAULTS.period;$('import-epoch').value=$('x-kind').value==='time'?first:DEFAULTS.epoch;
  $('timing-options').hidden=$('x-kind').value!=='time';$('import-options').hidden=false;$('load-file-button').disabled=false;
  const table=document.createElement('table'),head=document.createElement('tr');
  for(const h of parsed.headers){const td=document.createElement('th');td.textContent=h;head.append(td);}table.append(head);
  for(const row of parsed.rows.slice(0,4)){const tr=document.createElement('tr');for(const v of row.cells){const td=document.createElement('td');td.textContent=v;tr.append(td);}table.append(tr);}
  $('data-preview').replaceChildren(table);
}

function download(name,content,type='application/json') {const blob=content instanceof Blob?content:new Blob([content],{type});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
async function loadExample(notify=true) {
  const id=++exampleRequest,choice=$('example-choice').value;
  try{
    const observed=OBSERVATION_EXAMPLES[choice];
    const tuned=choice==='kepler-tuned', previewPreset=choice==='hot-g2837-preview';
    const path=tuned?'examples/kepler-4544587-time.json':previewPreset?'examples/observed-g2837.json':observed?.path||choice;
    let data;
    if(filterExamples.has(choice))data=structuredClone(filterExamples.get(choice));
    else{
      const response=await fetch(new URL('../'+path,import.meta.url));
      if(!response.ok)throw Error('The example could not be loaded.');
      data=observed?observationDataset(observed,parseText(await response.text())):await response.json();
    }
    if(id!==exampleRequest || choice!==$('example-choice').value || state.fitting)return;
    data=withObservedStarter(choice,data,colabNativeMode);
    if(colabNativeMode){
      if(data.provenance?.observation_passband==='TESS')data.observed_passband='TESS:T';
      if(observed)data.observed_passband=observed.passband;
      if(choice==='examples/observed-v2612-oph.json')data.observed_passband='Johnson:V';
    }
    // The default simulated observations were generated in the native Johnson V band.
    if(choice==='example.json')data.observed_passband??='Johnson:V';
    let parameters=observed?observed.parameters:choice==='example.json'?DEFAULTS:(data.truth||data.starting_parameters);
    if(previewPreset && g2837PreviewPreset){
      const m=g2837PreviewPreset;
      parameters={...parameters,...m.fixed,hot_atmosphere:m.mode,hot_efficiency:m.mode==='tmap_sdO'?.52:.94};
      const vals=m.keys.map((k,i)=>{
        const v=k==='secondary_teff'?3600:parameters[k];
        return Number.isFinite(v)&&v>=m.lo[i]&&v<=m.hi[i]?v:(m.lo[i]+m.hi[i])/2;
      });
      for(let i=0;i<m.keys.length;i++)if(m.keys[i]!=='secondary_teff')parameters[m.keys[i]]=vals[i];
      const t2=m.keys.indexOf('secondary_teff');
      if(t2>=0)parameters.temperature_ratio=vals[t2]/parameters.primary_teff;
      data.description='Published V photometry and RVs · separate local '+m.mode+' preview starting parameters';
    }
    installDataset(tuned?{...data,name:'Kepler · KIC 4544587 (tuned, unfolded)'}:data,
      tuned?{...parameters,...KIC_TUNED}:parameters);
    if(notify)toast('Loaded '+(tuned?'the tuned KIC 4544587 example':data.name)+'.');
  }catch(e){if(id===exampleRequest)toast(cleanError(e));}
}
async function prepJointPresets() {
  const specs=[
    ['joint-native-preset','joint-fit-demo.json',true],
    ['joint-v570-preset','v570-per-joint.json',false],
  ];
  for(const [id,file,simulated] of specs) {
    (async()=>{
      const response=await fetch(new URL('../examples/'+file,import.meta.url));
      if(!response.ok)return;
      const recipe=await response.json();
      if(!recipe.parameters||!Array.isArray(recipe.datasets)||!recipe.datasets.length||!Array.isArray(recipe.rv_datasets))return;
      const button=$(id);button.hidden=false;
      button.onclick=()=>{
        $('joint-data-error').textContent='';
        try{
          const p={...DEFAULTS,...recipe.parameters},lc=recipe.datasets.map(item=>({
            ...item,name:item.name??item.label??'Photometry',synthetic:simulated,
            epoch:p.epoch,period:p.period,provenance:item.provenance??recipe.provenance,
          }));
          for(const d of lc)validateDataset(d);
          const axis=recipe.rv_datasets[0]?.x_kind;
          if(recipe.rv_datasets.some(d=>d.x_kind!==axis))throw Error('The example velocity table has inconsistent coordinates.');
          const rv={axis,gamma:0,use_shared_ephemeris:axis==='time',source:recipe.name??(simulated?'Simulated velocities':'Published velocities'),rows:[]};
          for(const d of recipe.rv_datasets){
            if(!['primary','secondary'].includes(d.component))throw Error('The example velocity component is invalid.');
            d.x.forEach((x,i)=>{const row=[x,null,null,null,null];const n=d.component==='primary'?1:2;row[n]=d.y[i];row[n+2]=d.sigma?.[i]??null;rv.rows.push(row);});
          }
          if(rv.rows.length)validateVelocity(rv);
          if(rv.rows.length&&axis===lc[0].x_kind) lc[0].radial_velocity=rv;
          installDataset(lc[0],p);
          jointFit.setPreset({extraPhotometry:lc.slice(1),radialVelocity:rv.rows.length?rv:null});
          if(Array.isArray(recipe.fit)){
            for(const box of $('fit-form').querySelectorAll('input[name=fit]'))box.checked=recipe.fit.includes(box.value)&&!box.disabled;
            jointFit.sync();
          }
          $('fit-dialog').close();
          toast((simulated?'Simulated':'Published')+' joint-fit example loaded. Open Fit selected parameters to run it.');
        }catch(e){$('joint-data-error').textContent=cleanError(e);}
      };
    })().catch(()=>{});
  }
}
function bindEvents() {
  jointFit=bindJointFit({native:colabNativeMode,modelBands:[...MODEL_BANDS].sort(compareBandLabels),bandLabel,parseText,parseVelocity,
    dataset:()=>state.dataset,params:()=>state.parameters,selectedBand,onVelocityChanged:()=>drawVelocityPlot(state.parameters,state.dataset,true)});
  if(colabNativeMode)prepJointPresets();
  $('fullscreen-button').onclick=toggleFullscreen;
  $('window-button').onclick=openFullWindow;
  document.addEventListener('fullscreenchange',syncFullscreenButton);
  $('undo-model').onclick=()=>stepModel(-1);
  $('redo-model').onclick=()=>stepModel(1);
  window.addEventListener('keydown',event=>{
    if(!(event.ctrlKey || event.metaKey) || event.altKey || document.querySelector('dialog[open]'))return;
    if(event.target.isContentEditable || event.target.closest('textarea,select,input:not([type="range"]):not([type="checkbox"])'))return;
    const key=event.key.toLowerCase();
    if(key!=='z' && key!=='y')return;
    const redo=key==='y' || event.shiftKey;
    if($(redo?'redo-model':'undo-model').disabled)return;
    event.preventDefault();stepModel(redo?1:-1);
  });

  const plotSettingsPanel=$('plot-settings');
  document.addEventListener('click',event=>{
    if(plotSettingsPanel.open&&!event.composedPath().includes(plotSettingsPanel))
      plotSettingsPanel.open=false;
  },true);

  for(const key of Object.keys(plotSettings)) {
    const checkbox=$('show-'+key);
    checkbox.checked=plotSettings[key];
    checkbox.addEventListener('change',()=>{
      plotSettings[key]=checkbox.checked;
      try { localStorage.setItem('phoebe.plot.settings',JSON.stringify(plotSettings)); } catch { /* Session only. */ }
      labelCurve(currentCurveLabel);
      drawPlots();
    });
  }
  $('residual-rescale').onclick=()=>{
    const residuals=currentResidualComparison()?.residual;
    if(plotSettings.signedLog||!residuals?.some(Number.isFinite))return;
    linearResidualLimit=residualLimit(residuals);
    drawChart($('residual-curve'),true);
  };
  $('rv-file').onchange=async event=>{
    const dataset=state.dataset,file=event.target.files[0];event.target.value='';
    if(!dataset || !file)return;
    try{
      const velocities=parseVelocity(await file.text(),dataset);
      if(dataset!==state.dataset)return;
      velocities.source=file.name;
      dataset.radial_velocity=velocities;
      jointFit.replaceVelocitySource();
      $('rv-error').textContent='';
      drawVelocityPlot(state.parameters,dataset,true);
    }catch(error){if(dataset===state.dataset)$('rv-error').textContent=error.message;}
  };
  const setVelocityOffset=event=>{
    const observations=activeVelocity(state.dataset);
    if(!observations)return;
    const value=event.target.valueAsNumber;
    if(!Number.isFinite(value)){event.target.value=displayGamma(observations);return;}
    velocityOffsets.set(observations,value);
    drawVelocityPlot(state.parameters,state.dataset);
  };
  $('rv-gamma').onchange=event=>{setVelocityOffset(event);recordModel();};
  $('rv-gamma-slider').oninput=setVelocityOffset;
  $('rv-gamma-slider').onchange=event=>{setVelocityOffset(event);recordModel();};
  $('rv-rescale').onclick=()=>drawVelocityPlot(state.parameters,state.dataset,true);
  for(const el of document.querySelectorAll('.close-dialog'))el.addEventListener('click',()=>el.closest('dialog').close());
  for(const dialog of document.querySelectorAll('dialog'))dialog.addEventListener('click',(e)=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close();}});
  $('guide-button').onclick=()=>$('guide-dialog').showModal();
  $('light-mesh').onchange=()=>parametersChanged();
  $('mesh-advice-shortcut').onclick=()=>{
    const advice=$('mesh-advice');
    if(advice.hidden)return;
    advice.scrollIntoView({block:'nearest'});
    advice.focus({preventScroll:true});
  };
  $('refine-mesh').onclick=()=>{
    if(state.fitting || $('mesh-advice').hidden)return;
    const advice=meshAdvice(state.parameters,nativeMesh(),plotPhases());
    if(!advice)return;
    if(advice.finer)$('light-mesh').value='8000';
    if(advice.denser)$('tidal-phases').value='513';
    parametersChanged();
  };
  $('tidal-phases').onchange=()=>{if(isHot(state.parameters) || state.parameters.distortion || modeOf(state.parameters)!=='detached')parametersChanged();};
  $('surface-workers').onchange=(event)=>{
    event.currentTarget.dataset.manualWorkers=event.currentTarget.value;
    if(state.current?.type==='compute' && (state.current.mode!=='detached' || state.current.tides || state.current.heating))startEngine();
  };
  $('engine-retry').onclick=startEngine;
  $('reset-button').onclick=()=>{
    const rv=activeVelocity(state.dataset);
    if(rv)velocityOffsets.delete(rv);
    const defaults=state.fileDefaults??DEFAULTS;
    const changed=Object.keys({...state.parameters,...defaults}).some(key=>state.parameters[key]!==defaults[key]);
    state.parameters={...defaults};
    hotSettingsSnapshot=null;
    for(const key of Object.keys(modeSnapshots))modeSnapshots[key]=null;
    modeSnapshots[modeOf(state.parameters)]={...state.parameters};
    Object.keys(zoomOptions).forEach(centerSlider);
    updateControlValues();recordModel();
    if(changed)parametersChanged(false,true);
    else drawVelocityPlot(state.parameters,state.dataset,true);
  };
  bindExamplesPicker(loadExample);
  for(const button of document.querySelectorAll('.quality'))button.onclick=()=>{state.quality=button.dataset.quality;document.querySelectorAll('.quality').forEach(b=>{b.classList.toggle('active',b===button);b.setAttribute('aria-pressed',String(b===button));});parametersChanged();scheduleCompute(50);};
  $('save-button').onclick=()=>{if(!state.dataset){toast('Load observations first.');return;}download('phoebe-lab-session.json',JSON.stringify({schema:'phoebe-lab-session-v1',parameters:state.parameters,reset_parameters:state.fileDefaults,dataset:savedObservationDataset(),quality:state.quality,mesh_target:meshOverride(),tidal_phases:Number($('tidal-phases').value),radius_preview:sessionRadiusSpec??undefined},null,2));};
  $('export-button').onclick=()=>{
    if(!currentExact())return;
    const runtime=state.result.runtime || (colabNativeMode?'Colab native Python':'Browser WebAssembly');
    const quoted='"'+String(runtime).replaceAll('"','""')+'"';
    const band=(selectedBand()!=='Johnson:V'||state.parameters.model_passband)?state.result.passband:null;
    const duration=state.result.integration_seconds;
    download('phoebe-model.csv','phase,normalized_flux,engine_runtime'+(band?',passband':'')+(duration?',integration_seconds':'')+'\n'+
      state.result.phases.map((x,i)=>`${x},${state.result.model[i]},${quoted}${band?','+band:''}${duration?','+duration:''}`).join('\n')+'\n','text/csv');
  };
  bindPrintReport({download,toast,snapshot:()=>{
    if(!state.dataset)return null;
    const exact=!!currentExact(),record=parameterRecord();
    const notes=[];
    if(ou5Band(state.dataset))notes.push('Ou 5 · WFC only · individual exposure times · one magnitude offset outside eclipse.'+
      (exact?' Weighted RMS '+state.result.comparison.weighted_rms_mag.toFixed(5)+' mag.':''));
    if(state.dataset.comparison_passband)notes.push(state.dataset.provenance?.model_note);
    if(savedStarter())notes.push('Saved matched-band PHOEBE starter. '+(state.dataset.provenance?.model_note??""));
    if(twoBlackbodies()&&!examplesOnly())notes.push('Both stars modeled as blackbodies in '+selectedBand()+'. Only the flux scale is matched automatically; physical parameters are not fitted.');
    if(state.dataset.model_passband_proxy&&selectedBand()==='Johnson:V')notes.push('Johnson V model proxy over '+state.dataset.band+' observations. This is not a matched-band fit.');
    else if(bandMismatch(state.dataset,state.parameters)&&!examplesOnly())notes.push('Model: '+bandLabel(selectedBand())+'; observations: '+bandLabel(observedBand(state.dataset))+'. This is a comparison across filters, not a matched-band fit.');
    if(dragView)notes.push('Displayed overlay: '+previewLabel()+'. Not a completed calculation for the displayed settings.');
    if(!$('previous-curve-key').hidden)notes.push('The dashed previous curve is a comparison, not a new calculation for the current settings.');
    if(!exact){
      const partial=exactPartial?.revision===state.revision;
      if(partial)notes.push('The native PHOEBE curve is partial; only '+exactPartial.phases.length+' phases have arrived.');
      else if(!dragView)notes.push('Display status: '+currentCurveLabel);
    }
    const rows=parameterTable(record);
    const band=rows.find(row=>row.parameter==='passband');
    if(examplesOnly()){band.value=savedStarter()?state.dataset.saved_starter.passband:'Not modeled';band.role=savedStarter()?'Saved starter only':'Observations only';}
    const mesh=currentOrbitMesh();
    const views=unphysicalReason()?[]:snapshotOrbitViews(state.parameters,mesh);
    return {exact,record,rows,notes,views,phasePlots:reportPhasePlots(),orbit:currentOrbitSummary(),phaseWindow:plotSettings.shiftedPhase?'−0.25 to +0.75':'−0.50 to +0.50',
      atmosphere:$('hot-atmosphere').selectedOptions[0]?.textContent||'Standard (CK2004)',
      runtime:colabNativeMode?'Colab native Python':'Browser WebAssembly'};
  }});
  $('figure-export-button').onclick=showFigureExport;
  $('download-figure-svg').onclick=()=>{try{const request=figureRequest();download('phoebe-light-curve.svg',scientificFigureSvg(request),'image/svg+xml');$('figure-error').textContent='';}catch(error){$('figure-error').textContent=error.message;}};
  $('download-figure-pdf').onclick=()=>{try{const request=figureRequest();download('phoebe-light-curve.pdf',scientificFigurePdf(request),'application/pdf');$('figure-error').textContent='';}catch(error){$('figure-error').textContent=error.message;}};
  $('download-figure-png').onclick=async()=>{
    try{const request=figureRequest(),scale=Number($('figure-png-scale').value);$('figure-error').textContent='Rendering PNG…';
      const blob=await svgPngBlob(scientificFigureSvg(request),request.width,request.height,scale);
      if(!currentExact())throw Error('Parameters changed while the PNG was rendering; export cancelled.');
      download('phoebe-light-curve.png',blob,'image/png');$('figure-error').textContent='';
    }catch(error){$('figure-error').textContent=error.message;}
  };
  $('parameter-export-button').onclick=downloadParameterRecord;
  $('parameter-summary-button').onclick=showParameterRecord;
  $('download-parameters-dialog').onclick=downloadParameterRecord;
  $('copy-parameters-excel').onclick=()=>{const report=parameterRecord();copyWithFallback(parameterTsv(report),'Excel-ready table');};
  $('copy-parameters').onclick=()=>copyWithFallback(JSON.stringify(parameterRecord(),null,2),'parameter JSON');
  $('stop-button').onclick=()=>{if(state.current?.type==='compute') {
    if(state.current.mode!=='detached'||state.current.tides||state.current.heating){
      clearInterval(elapsedTimer);clearTimeout(computeTimer);
      state.worker.terminate();state.worker=null;state.current=null;state.queued=false;
      state.ready=false;engineFailed=true;setBusy(false);
      $('engine-pill').textContent='Engine stopped';
      $('engine-title').textContent='Surface calculation stopped';$('engine-detail').textContent='Change a parameter or retry to restart.';
      $('engine-banner').hidden=false;$('engine-retry').hidden=false;
      status('Stopped · surface calculation');return;
    }
    state.current.stopped=true;status('Stopping after this batch…','busy');return;
  }toast(colabNativeMode?'Calculation stopped. Reconnecting to the native runtime.':'Calculation stopped. Restarting the cached browser engine.');startEngine();};
  $('dataset-details-button').onclick=()=>{
    const dataset=state.dataset;
    if(!dataset)return;
    $('dataset-details-title').textContent=dataset.name||'Uploaded observations';
    const text=[];
    const add=value=>{
      if(Array.isArray(value)){value.forEach(add);return;}
      if(typeof value==='string'&&value.trim()&&!text.includes(value))text.push(value);
    };
    [dataset.description,dataset.comments,dataset.comment,dataset.notes].forEach(add);
    const p=dataset.provenance??{};
    for(const key of ['comments','comment','notes','model_note','model_notes','timing_note','uncertainty_note',
      'processing','starting_parameters_basis','credit','license_note'])add(p[key]);
    $('dataset-details-text').textContent=text.join('\n\n')||'No description or comments were included with this file.';
    $('dataset-details-dialog').showModal();
  };
  $('import-button').onclick=()=>{$('import-error').textContent='';$('import-dialog').showModal();};
  $('x-kind').onchange=()=>$('timing-options').hidden=$('x-kind').value!=='time';
  $('data-file').onchange=async(e)=>{
    // Hide the previous file's fields while reading. A new passband choice
    // must belong to the file that will actually be loaded.
    parsedFile=null;$('import-options').hidden=true;$('load-file-button').disabled=true;
    const file=e.target.files[0];if(!file)return;$('import-error').textContent='';
    try {
      if(/\.(phoebe|bundle|out|ps|model)$/i.test(file.name)) {
        if(!canOpenAdvancedWorkspace(colabNativeMode))throw Error(NATIVE_PROJECT_ERROR);
        $('import-dialog').close();nativeFiles.openFile(file);return;
      }
      if(file.size>5000000 && !file.name.toLowerCase().endsWith('.json'))throw Error('Choose a file smaller than 5 MB.');
      const text=await file.text();
      if(e.target.files[0]!==file)return;
      if(file.name.toLowerCase().endsWith('.json')) {
        const project=JSON.parse(text);
        if(isNativeProjectJson(project)){
          if(!canOpenAdvancedWorkspace(colabNativeMode))throw Error(NATIVE_PROJECT_ERROR);
          $('import-dialog').close();nativeFiles.openFile(file);return;
        }
        if(project.schema!=='phoebe-lab-session-v1')throw Error('This is not a PHOEBE Lab session file.');
        for(const model of [project.parameters,project.reset_parameters].filter(Boolean)){
          for(const [key,spec] of parameterInputs){
            const value=Number(model[key]??DEFAULTS[key]);
            if(isHot(model)&&!colabNativeMode)throw Error('Open this hot-primary session in the native Colab notebook.');
            const [lo,hi]=limitsFor(key,spec.min,spec.max,model);
            if(!Number.isFinite(value)||value<lo||value>hi)throw Error(`The saved ${key} value is outside this app’s supported range.`);
          }
          if(model.model_passband!=null&&!MODEL_BANDS.includes(model.model_passband)&&!(ou5Band(project.dataset)&&OU5_BANDS.includes(model.model_passband)))throw Error('Unsupported model passband.');
          if(model.hot_atmosphere!=null&&!['standard','blackbody','tmap_sdO'].includes(model.hot_atmosphere))throw Error('Unsupported hot atmosphere.');
          if(isHot(model)&&modeOf(model)!=='detached')throw Error('Hot-primary mode requires a detached model.');
          for(const key of ['contact','semidetached','distortion','irradiation'])if(model[key]!=null&&typeof model[key]!=='boolean')throw Error(`The saved ${key} setting is invalid.`);
          if(model.donor!=null&&!['primary','secondary'].includes(model.donor))throw Error('The saved donor setting is invalid.');
        }
        if(project.mesh_target!=null && !nativeTargets.includes(project.mesh_target))throw Error('Unsupported native mesh size.');
        $('light-mesh').value=project.mesh_target??'';
        $('tidal-phases').value=project.tidal_phases===129?'129':'513'; // Older sessions used 513.
        state.quality=project.quality==='refined'?'refined':'preview';
        document.querySelectorAll('.quality').forEach(b=>{const active=b.dataset.quality===state.quality;b.classList.toggle('active',active);b.setAttribute('aria-pressed',String(active));});
        installDataset(project.dataset,project.parameters,{restore:true,baseline:project.reset_parameters,radiusPreview:project.radius_preview});$('import-dialog').close();toast('Restored the saved session.');return;
      }
      prepareImport(parseText(text),file.name);
    }catch(error){$('import-error').textContent=cleanError(error);$('load-file-button').disabled=true;}
  };
  $('import-form').onsubmit=(e)=>{
    e.preventDefault();if(!parsedFile)return;
    try {
      const xc=Number($('x-column').value),yc=Number($('y-column').value),sc=$('sigma-column').value;
      if(xc===yc)throw Error('Choose different coordinate and brightness columns.');
      const d={name:parsedFile.name,x_kind:$('x-kind').value,y_kind:$('y-kind').value,x:[],y:[],sigma:sc==='none'?null:[],period:Number($('import-period').value),epoch:Number($('import-epoch').value),synthetic:false};
      const read=(row,col)=>{const value=row.cells[col];if(value===undefined||value.trim()===''||!Number.isFinite(Number(value)))throw Error(`Row ${row.line} has an invalid value in column ${col+1}.`);return Number(value);};
      for(const row of parsedFile.rows){d.x.push(read(row,xc));d.y.push(read(row,yc));if(d.sigma)d.sigma.push(read(row,Number(sc)));}
      d.observed_passband=$('import-passband').value||null;
      if(colabNativeMode){
        const exposure=$('import-integration-seconds').valueAsNumber;
        Object.assign(d,lightSettings(Number.isNaN(exposure)?0:exposure,$('import-third-light').valueAsNumber||0));
        const ec=$('import-exposure-column').value;
        if(ec!=='none'){
          if(exposure>0)throw Error('Select an exposure column or enter a constant exposure, not both.');
          if([String(xc),String(yc),sc].includes(ec))throw Error('Choose a separate column for exposure time.');
          d.exposure_seconds=parsedFile.rows.map(row=>read(row,Number(ec)));
        }
      }
      if(parsedFile.comments)d.comments=parsedFile.comments;
      installDataset(d);$('import-dialog').close();toast(`Loaded ${d.x.length} observations.`);
    }catch(error){$('import-error').textContent=cleanError(error);}
  };
  $('fit-button').onclick=()=>{$('fit-error').textContent='';jointFit.sync();$('fit-dialog').showModal();};
  $('fit-result-button').onclick=()=>{const fit=currentExact();if(!fit?.fit)return;renderFitSummary(fit,bandLabel);$('fit-result-dialog').showModal();};
  $('fit-result-export').onclick=()=>{const result=currentExact();if(!result?.fit)return;download('phoebe-fit-diagnostics.json',JSON.stringify({
    parameters:result.parameters,fit:result.fit,photometry:result.photometry,radial_velocity:result.radial_velocity},null,2));};
  $('fit-inclination-only').onclick=()=>{
    if(state.busy){$('fit-error').textContent='Wait for the current model to finish.';return;}
    $('fit-dialog').close();requestModel('fit',['inclination']);
  };
  $('fit-form').onsubmit=e=>{
    e.preventDefault();
    const keys=[...document.querySelectorAll('input[name=fit]:checked')].filter(x=>!x.disabled&&!x.closest('[hidden]')).map(x=>x.value);
    try{
      if(!keys.length)throw Error('Select at least one parameter.');
      if(keys.includes('omega')&&state.parameters.eccentricity===0&&!keys.includes('eccentricity'))
        throw Error('Also select eccentricity to fit periastron angle from a circular orbit.');
      if(state.busy)throw Error('Wait for the current model to finish.');
      const expanded=jointFit.payload(keys);
      $('fit-dialog').close();requestModel('fit',keys,expanded);
    }catch(error){$('fit-error').textContent=cleanError(error);}
  };
  $('light-curve').addEventListener('pointermove',(e)=>{
    const canvas=$('light-curve'),c=canvas.chart;if(!c||!c.data.phase.length)return;
    const rect=canvas.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;
    let nearest=-1,distance=18;
    c.data.phase.forEach((phase,i)=>{const d=Math.hypot(c.phaseX(phase)-x,c.py(c.data.flux[i])-y);if(d<distance){nearest=i;distance=d;}});
    let tip=$('plot-tooltip');if(!tip){tip=document.createElement('div');tip.id='plot-tooltip';tip.className='plot-tooltip';canvas.parentElement.append(tip);}
    tip.hidden=nearest<0;if(nearest<0)return;
    tip.textContent=`Phase ${displayedPhase(c.data.phase[nearest],c.start).toFixed(4)} · Flux ${c.data.flux[nearest].toFixed(4)}`;tip.style.left=`${Math.min(x+10,c.w-220)}px`;tip.style.top=`${Math.max(7,y-35)}px`;
  });
  $('light-curve').addEventListener('pointerleave',()=>{if($('plot-tooltip'))$('plot-tooltip').hidden=true;});
  new ResizeObserver(drawPlots).observe($('light-curve'));
}

const {makePredictor}=await import('../experiment/predict.mjs?v=47e171fda8bf7415');
const artifact=await (await fetch(new URL('../experiment/display-model.json?v=51c7e6a97f6685df',import.meta.url))).json();
if(artifact.schema!==1 || artifact.accepted!==true) throw Error('A validated display model is required.');
const {makeJointPredictor}=await import('../experiment/joint_predict.mjs?v=5562a96a73d237db');
const jointSpec=await (await fetch(new URL('../experiment/joint.json?v=2f7ab5f687f515f8',import.meta.url))).json();
const joint=makeJointPredictor(jointSpec), paired=makePredictor(artifact);
const {makeDiscModel}=await import('../experiment/discs.mjs?v=55a956a80f13dcfd');
const {makeEightPredictor}=await import('../experiment/eight_predict.mjs');
const eightSpec=await (await fetch(new URL('../experiment/eight.json',import.meta.url))).json();
const discModel=makeDiscModel(artifact.table,artifact.n,artifact.fixed);
const exploratory=makeEightPredictor(eightSpec,discModel);
// Surface-preview assets load independently; exact calculations do not depend on them.
Promise.all([
  import('../experiment/surface_predict.mjs?v=e7747d141ba9063d'),
  fetch(new URL('../experiment/surface.json',import.meta.url)).then(response=>{
    if(!response.ok) throw Error(`Surface preview data returned ${response.status}`);
    return response.json();
  }),
]).then(([module,specs])=>{predictSurface=module.makeSurfacePredictor(specs,discModel);refreshPreview();})
  .catch(error=>console.warn('Surface drag preview unavailable',error));
Promise.all([
  import('../experiment/surface_predict.mjs?v=e7747d141ba9063d'),
  fetch(new URL('../experiment/temperature-tides.json?v=c6980a8ff31771f6',import.meta.url)).then(response=>{
    if(!response.ok)throw Error(response.status);
    return response.json();
  }),
]).then(([module,sweeps])=>{
  predictTemperature=module.makeTemperaturePredictor(sweeps);
  refreshPreview();
}).catch(error=>console.warn('Temperature sweep unavailable',error));
Promise.all([
  import('../experiment/broad-predict.mjs?v=5ec4cc7cc1c776c2'),
  fetch(new URL('../experiment/broad-model.json',import.meta.url)).then(r=>r.json()),
  fetch(new URL('../study/table.json?v=dae38a397d622654',import.meta.url)).then(r=>r.json()),
]).then(([module,spec,table])=>{
  predictBroad=module.makeBroadPredictor(spec,table);
  refreshPreview();
}).catch(error=>console.warn('Broad slider preview unavailable',error));
Promise.all([
  import('../experiment/near-lobe.mjs?v=5402c5211bfbd7c5'),
  fetch(new URL('../experiment/near-lobe-model.json?v=65656d7dc425af16',import.meta.url)).then(r=>r.json()),
  fetch(new URL('../study/table.json?v=dae38a397d622654',import.meta.url)).then(r=>r.json()),
]).then(([module,spec,table])=>{
  predictNear=module.makeNearPredictor(spec,table);
  refreshPreview();
}).catch(error=>console.warn('Near-lobe preview unavailable',error));
Promise.all([
  import('../experiment/surface_predict.mjs?v=e7747d141ba9063d'),
  fetch(new URL('../experiment/eccentric-lobe.json?v=e111e69153377790',import.meta.url))
    .then(response=>{if(!response.ok)throw Error(response.status);return response.json();}),
]).then(([module,spec])=>{
  predictEccentricSweep=module.makeEccentricLobePredictor(spec);
  eccentricSweepSpec=spec;
  refreshPreview();
}).catch(error=>console.warn('Near-lobe eccentricity sweep unavailable',error));
fetch(new URL('../experiment/near-roche-reference.json?v=658bddb7c8e01386',import.meta.url))
  .then(response=>{if(!response.ok)throw Error(response.status);return response.json();})
  .then(reference=>{nearRocheReference=reference;refreshPreview();})
  .catch(error=>console.warn('Near-lobe reference unavailable',error));
Promise.all([
  import('../experiment/literature-local-predict.mjs?v=local1'),
  fetch(new URL('../experiment/literature-local-model.json?v=local1',import.meta.url)).then(response=>{if(!response.ok)throw Error(response.status);return response.json();}),
]).then(([module,spec])=>{predictLiteratureLocal=module.makeLiteratureLocalPredictor(spec);refreshPreview();})
  .catch(error=>console.warn('Published-system neighborhood preview unavailable',error));
Promise.all([
  import('../experiment/contact-predict.mjs?v=confidence1'),
  fetch(new URL('../experiment/contact-model.json',import.meta.url)).then(response=>{
    if(!response.ok)throw Error(response.status);
    return response.json();
  }),
]).then(([module,spec])=>{
  predictContact=module.makeContactPredictor(spec);
  refreshPreview();
}).catch(error=>console.warn('Contact preview unavailable',error));
Promise.all([
  import('../experiment/contact-predict.mjs?v=period-range1'),
  fetch(new URL('../experiment/contact-range-model.json?v=period-range1',import.meta.url)).then(response=>{
    if(!response.ok)throw Error(response.status);
    return response.json();
  }),
]).then(([module,spec])=>{
  predictContactRange=module.makeContactPredictor(spec);
  refreshPreview();
}).catch(error=>console.warn('Wider contact preview unavailable',error));
Promise.all([
  import('../experiment/semi-predict.mjs?v=confidence1'),
  fetch(new URL('../experiment/semi-model.json',import.meta.url)).then(response=>{if(!response.ok)throw Error(response.status);return response.json();}),
]).then(([module,spec])=>{predictSemi=module.makeSemiPredictor(spec);refreshPreview();})
  .catch(error=>console.warn('Semi-detached preview unavailable',error));
Promise.all([
  import('../experiment/observed-range-predict.mjs?v=observed1'),
  fetch(new URL('../experiment/observed-range-model.json.gz?v=observed1',import.meta.url)).then(r=>{
    if(!r.ok)throw Error(r.status);
    return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).json();
  }),
  fetch(new URL('../study/table.json?v=dae38a397d622654',import.meta.url)).then(r=>r.json()),
]).then(([module,spec,table])=>{predictObservedRange=module.makeObservedRangePredictor(spec,table);refreshPreview();})
  .catch(error=>console.warn('Observed-range preview unavailable',error));
Promise.all([
  import('../experiment/kic-surface-predict.mjs?v=kic2'),
  fetch(new URL('../experiment/kic-surface-model.json?v=kic1',import.meta.url)).then(r=>{
    if(!r.ok)throw Error(r.status);
    return r.json();
  }),
]).then(([module,spec])=>{predictKicSurface=module.makeKicSurfacePredictor(spec);refreshPreview();})
  .catch(error=>console.warn('KIC tides and heating preview unavailable',error));
Promise.all([
  import('../experiment/cabbage-range-predict.mjs?v=blackbody1'),
  fetch(new URL('../experiment/cabbage-range-model.json.gz?v=catalog1',import.meta.url)).then(r=>{
    if(!r.ok)throw Error(r.status);
    return new Response(r.body.pipeThrough(new DecompressionStream('gzip'))).json();
  }),
]).then(([module,spec])=>{predictCatalogRange=module.makeCabbageRangePredictor(spec);refreshPreview();})
  .catch(error=>console.warn('Catalog-range preview unavailable',error));
Promise.all([
  import('../experiment/cabbage-range-predict.mjs?v=blackbody1'),
  fetch(new URL('../experiment/primary-donor-neighborhood.json?v=primary-donor2',import.meta.url)).then(r=>{
    if(!r.ok)throw Error(r.status);
    return r.json();
  }),
]).then(([module,spec])=>{predictPrimaryDonor=module.makeCabbageRangePredictor(spec);refreshPreview();})
  .catch(error=>console.warn('Primary-donor neighborhood preview unavailable',error));
fetch(new URL('../experiment/primary-temperature-model.json?v=teff1',import.meta.url))
  .then(r=>{if(!r.ok)throw Error(r.status);return r.json();})
  .then(spec=>{predictPrimaryTemperature=makePrimaryTemperaturePredictor(spec);refreshPreview();})
  .catch(error=>console.warn('Primary temperature native grids unavailable',error));
Promise.all([
  import('../experiment/cabbage-range-predict.mjs?v=blackbody1'),
  fetch(new URL('../experiment/broad-blackbody-preview.json?v=blackbody1',import.meta.url))
    .then(r=>{if(!r.ok)throw Error(r.status);return r.json();}),
]).then(([module,spec])=>{predictBlackbodyRange=module.makeCabbageRangePredictor(spec);refreshPreview();})
  .catch(error=>console.warn('Blackbody preview unavailable',error));
Promise.all([
  import('../experiment/cabbage-range-predict.mjs?v=blackbody1'),
  fetch(new URL('../experiment/long-contact-blackbody.json?v=longcontact1',import.meta.url))
    .then(r=>{if(!r.ok)throw Error(r.status);return r.json();}),
]).then(([module,spec])=>{
  const guide=module.makeCabbageRangePredictor(spec);
  predictLongContact=p=>{const curve=guide(p);return curve?{...curve,longContact:true}:null;};
  refreshPreview();
}).catch(error=>console.warn('Long-period contact guide unavailable',error));
Promise.all([
  import('../experiment/grazing-predict.mjs?v=grazing1'),
  fetch(new URL('../experiment/grazing-calibration.json?v=grazing1',import.meta.url))
    .then(r=>{if(!r.ok)throw Error(r.status);return r.json();}),
]).then(([module,spec])=>{
  predictGrazing=module.makeGrazingPredictor(spec);
  refreshPreview();
}).catch(error=>console.warn('Grazing eclipse guide unavailable',error));
const regionDetails=document.createElement('details');
regionDetails.className='small';
const regionTitle=document.createElement('summary');
regionTitle.textContent='Surface preview ranges';
regionDetails.append(regionTitle);
const regionLabels={inclination:'Inclination (°)',radius_primary:'Primary radius / separation',
  radius_secondary:'Secondary radius / separation',temperature_ratio:'Temperature ratio',
  mass_ratio:'Mass ratio',period:'Period (days)',eccentricity:'Eccentricity',omega:'Periastron (°)'};
Promise.all([
  import('../experiment/regional-surface.mjs?v=8d3e42c13d757728'),
  fetch(new URL('../experiment/regional-model.json?v=856518b1d926d27c',import.meta.url)).then(r=>r.json()),
  fetch(new URL('../study/table.json?v=dae38a397d622654',import.meta.url)).then(r=>r.json()),
  fetch(new URL('../experiment/non-eclipsing-tides.json?v=13d5f07ced6b33cf',import.meta.url))
    .then(response=>{if(!response.ok)throw Error(response.status);return response.json();})
    .catch(error=>{console.warn('Non-eclipsing tidal preview unavailable',error);return {regions:[]};}),
]).then(([module,spec,table,clear])=>{
  const regions=[...clear.regions.filter(r=>r.preferInOverlap),...spec.regions,
    ...clear.regions.filter(r=>!r.preferInOverlap)];
  predictRegional=module.makeRegionalPredictor({regions},table);
  refreshPreview();
  for(const region of regions){
    const title=document.createElement('strong'), limits=document.createElement('p');
    title.textContent=region.title+' · '+Object.keys(region.models).map(k=>({tides:'tides',heat:'heating',both:'both together'})[k]).join(', ');
    limits.textContent=Object.entries(region.domain || region.bounds).map(([k,[lo,hi]])=>
      regionLabels[k]+' '+lo+'–'+hi).join(' · ');
    if(region.minSeparationRatio) limits.textContent+=' · Heating off. The projected separation bound at periastron must exceed '+region.minSeparationRatio+' times the summed radii.';
    regionDetails.append(title,limits);
  }
  const note=document.createElement('p');
  note.textContent='With tides on and irradiation off, both built-in reference binaries also support a temperature-ratio sweep from 0.58 to 1.10 at their preset geometry. The broad slider model covers additional detached systems when both stellar atmospheres lie inside the tested table and both radii are within 85% of their periastron Roche lobes. The near-lobe preview covers additional detached systems at 85–99.5% estimated lobe filling, periods of 1.5–12 days, inclinations of at least 8°, and temperature ratios of at least 0.65 when the atmosphere table supports both stars. At the near-Roche example geometry, all four settings also cover eccentricities 0.240–0.276 and temperature ratios 0.99–1.07 together. Release a slider to start PHOEBE at the selected resolution.';
  regionDetails.append(note);
  $('parameter-controls').before(regionDetails);
}).catch(error=>console.warn('Regional surface preview unavailable',error));
const ranges=GROUPS.flatMap(group=>group.items);
// Original training domain of the general display models, independent of the editable radius.
const inSliderRanges=p=>ranges.every(([k,label,lo,hi])=>Number.isFinite(p[k]) && lo<=p[k] && p[k]<=hi);
predictDisplay=p=>joint(p) ?? paired(p) ??
  (!p.distortion && !p.irradiation && inSliderRanges(p)
    ? exploratory(p) : null);
const coverage=document.createElement('p');
coverage.className='muted small';
coverage.textContent='Green previews are within tested coverage, yellow marks a tested edge or sparse region, and red marks an unvalidated estimate. No curve is drawn for an unphysical geometry or when no defensible estimate exists. Native PHOEBE alone supplies fit statistics and export.';
$('parameter-controls').before(coverage);
document.querySelector('#curve-title + span').textContent='Drag preview · green tested / yellow caution / red unvalidated';
const nativeFiles=bindNativeFiles(()=>{
  if(!state.dataset || state.result?.revision!==state.revision || state.busy)
    throw Error('Wait for the current exact lab result before creating a native bundle.');
  return {parameters:{...state.parameters},dataset:state.dataset,quality:state.result.quality,phases:state.result.phases};
});
renderControls();bindEvents();drawPlots();
const picker=$('example-choice');
if(colabNativeMode){
  const filtersReady=preloadFilterExamples(picker).catch(error=>console.warn('Filter examples unavailable',error));
  const szHerV=picker.querySelector('option[value="observed-sz-her"]');
  for(const key of ['observed-sz-her-b','observed-sz-her','observed-sz-her-i','observed-sz-her-r']){
    const preset=OBSERVATION_EXAMPLES[key];
    const option=key===szHerV.value?szHerV:new Option(preset.name,key);
    option.dataset.szHerBand=bandLabel(preset.passband);
    if(key==='observed-sz-her-b')szHerV.before(option);
    if(key==='observed-sz-her-r'||key==='observed-sz-her-i')szHerV.after(option);
  }
  const staged=globalThis.PHOEBE_COLAB_NATIVE?.passbands?.['Bolometric:900-40000'];
  if(staged){
    const info=document.createElement('p');
    info.className='muted small';
    info.textContent='Official bolometric table staged for this runtime · '+staged.timestamp+' · SHA-256 '+staged.sha256.slice(0,12);
    $('hot-extras').append(info);
  }
  try{
    const [atlas,surrogates]=await Promise.all(['../examples/hot-atlas.json','../examples/hot-preview-models.json'].map(async path=>{
      const r=await fetch(new URL(path,import.meta.url));if(!r.ok)throw Error(path+' returned '+r.status);
      return r.json();
    }).map((promise,i)=>i===1?promise.catch(()=>({models:[]})):promise));
    hotPreviewSpecs=surrogates.models??[];
    const group=$('hot-example-group');
    const hashes=globalThis.PHOEBE_COLAB_NATIVE?.table_sha256;
    const valid=hotPreviewSpecs.filter(m=>m.atlas_id==='g2837' && m.accepted &&
      ['Bolometric:900-40000','Johnson:V'].every(b=>hashes?.[b] && hashes[b]===m.table_sha256?.[b]));
    g2837PreviewPreset=valid.find(m=>m.mode==='tmap_sdO')??valid[0]??null;
    if(g2837PreviewPreset)group.append(new Option('PN G283.7−05.1 · V-band local preview settings','hot-g2837-preview'));
    for(const item of atlas.examples??[]){
      const option=new Option(item.label,item.path);
      option.dataset.target=item.id;
      if(item.detail)option.dataset.detail=item.detail;
      group.append(option);
    }
  }catch(error){console.warn('Hot-star atlas extras unavailable',error);}
  await filtersReady;
}
const exampleSlug=new URLSearchParams(location.search).get('example');
const linked=Array.from(picker.options).find(option=>option.value==='examples/'+exampleSlug+'.json' ||
  (option.value===exampleSlug && (exampleSlug==='kepler-tuned' || filterExamples.has(exampleSlug))));
const linkedObserved=Array.from(picker.options).find(option=>option.value==='observed-'+exampleSlug);
if(linked||linkedObserved)picker.value=(linked||linkedObserved).value;
await loadExample(false);
exampleCatalogReady=true;
$('browse-examples').disabled=state.fitting;
startEngine();

bindWorkbenchPanes();

import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../site/assets/app.js',import.meta.url),'utf8');
const block=(start,end)=>{const a=source.indexOf(start), b=source.indexOf(end,a+start.length);if(a<0||b<0)throw Error(start);return source.slice(a,b)};
// Run the workbench history and event handlers with DOM and engine doubles.
new Function(`const centerSlider=()=>{};
const DEFAULTS={q:1}, source={gamma:3}, state={parameters:{q:1},fileDefaults:{q:1},dataset:{},fitting:false};
let rv=source, pointerHeld=false, hotSettingsSnapshot;
const modeSnapshots={}, zoomOptions={}, velocityOffsets=new WeakMap(), els={};
const $=id=>els[id]??(els[id]={}), activeVelocity=()=>rv, displayGamma=r=>r?(velocityOffsets.get(r)??r.gamma??0):0;
let compute=0,draw=0;
const drawVelocityPlot=()=>draw++,parametersChanged=()=>compute++,updateControlValues=()=>{},isHot=()=>false,modeOf=()=> 'detached';
${block('const modelHistory=[];', 'let latestCompleted')}
${block('  const setVelocityOffset=event=>', "  $('rv-rescale')")}
${block("  $('reset-button').onclick=()=>{", '  bindExamplesPicker')}
const assert=(ok,why)=>{if(!ok)throw Error(why)};
recordModel();
const slide=(e,v)=>$('rv-gamma-slider')[e]({target:{valueAsNumber:v}});
slide('oninput',5);slide('oninput',6);slide('onchange',7);
assert(historyIndex===1 && displayGamma(rv)===7,'one record per drag');
stepModel(-1);assert(displayGamma(rv)===3 && compute===0,'undo restores RV without compute');
stepModel(1);assert(displayGamma(rv)===7 && compute===0,'redo restores RV without compute');
$('rv-gamma').onchange({target:{valueAsNumber:12.34}});assert(displayGamma(rv)===12.34,'numeric input');
$('reset-button').onclick();assert(displayGamma(rv)===3 && compute===0,'gamma-only reset');
stepModel(-1);assert(displayGamma(rv)===12.34 && compute===0,'undo reset');
state.parameters.q=2;recordModel();$('reset-button').onclick();assert(state.parameters.q===1&&displayGamma(rv)===3&&compute===1,'combined reset');stepModel(-1);assert(state.parameters.q===2&&displayGamma(rv)===12.34,'combined undo');
rv={gamma:-4};stepModel(-1);assert(displayGamma(rv)===-4,'no leakage to a different RV source');
rv=undefined;modelHistory.length=0;historyIndex=-1;recordModel();$('reset-button').onclick();assert(displayGamma(rv)===0,'no RV source');
return {draw,compute};`)();
console.log('RV offset history and reset passed');

// A display-only contact fallback for measured stellar scales. Approximate
// the change in Johnson V contrast by querying a 6300 K contact surrogate
// at the equivalent blackbody contrast. Keep the actual orbit and fill-out.
import {geometryPhysicalReason} from './preview-confidence.mjs';

const refTemperature=6300;
const hvOverK=26160; // 550 nm, a Johnson V approximation.
const inRange=(x,min,max)=>Number.isFinite(x)&&x>=min&&x<=max;

export function contactTemperaturePreview(p,predictReference) {
  if(!p.contact || p.semidetached || p.eccentricity!==0 || p.irradiation!==false ||
     p.primary_teff===refTemperature ||
     !inRange(p.primary_teff,4500,12000) || !inRange(p.primary_teff*p.temperature_ratio,3500,14000) ||
     !inRange(p.primary_mass,.8,3) || geometryPhysicalReason(p))return null;
  const contrast=Math.expm1(hvOverK/p.primary_teff)/Math.expm1(hvOverK/(p.primary_teff*p.temperature_ratio));
  const atReference=hvOverK/(refTemperature*Math.log1p(Math.expm1(hvOverK/refTemperature)/contrast));
  if(!Number.isFinite(atReference))return null;
  const model=predictReference({...p,primary_mass:1.2,primary_teff:refTemperature,temperature_ratio:atReference});
  if(!model || model.previewConfidence==='outside' || model.boundaryHeld ||
     !model.model?.every(v=>Number.isFinite(v)&&v>0))return null;
  return {...model,previewConfidence:'outside',exploratory:true,contactTemperatureSketch:true};
}

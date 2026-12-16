import {coordinates, coefficients, squaredDistance, regime, physicalHotCurve, withinLimits} from '../wide-hot.mjs';
import {freeLobeRadius, geometryPhysicalReason} from '../../preview-confidence.mjs';
import {fingerprints} from './fingerprints.mjs';

function nearNativeSuccesses(cases, point) {
  const nearest = [Infinity, Infinity, Infinity];
  let closestFailure = Infinity;
  for (const [x, success] of cases) {
    const d = squaredDistance(point, x);
    if (!success) closestFailure = Math.min(closestFailure, d);
    else if (d < nearest[2]) {
      nearest[2] = d;
      nearest.sort((a,b) => a-b);
    }
  }
  return nearest[2] <= 3 && nearest[2] * 1.5 < closestFailure;
}

function atmosphereSupported(policy, p) {
  const q = p.mass_ratio, mass = p.primary_mass, temp = p.primary_teff;
  const r = p.radius_primary, s = p.radius_secondary;
  const axis = 4.20828 * Math.cbrt(mass * (1+q) * p.period**2);
  const gravity2 = 4.438 + Math.log10(mass*q/(axis*s)**2);
  if (gravity2 >= 4.979) return false;
  const secondary = [gravity2/.04, temp*p.temperature_ratio/1150,
    2*s/freeLobeRadius(q,'primary'), temp*Math.sqrt(r)*p.hot_efficiency**.25/16000];
  const mode = p.hot_atmosphere;
  if (!nearNativeSuccesses(policy.nativeGuard[mode+'/secondary'],secondary)) return false;
  if (mode === 'blackbody') return true;
  const primary = [(4.438+Math.log10(mass/(axis*r)**2))/.08, temp/5500, 2*r/freeLobeRadius(q,'secondary')];
  return nearNativeSuccesses(policy.nativeGuard[mode+'/primary'],primary);
}

function confidence(policy, p, point, depths) {
  const mode=p.hot_atmosphere;
  if (point.at(-1)<=1.08 && depths.some((value,i) => Math.abs(value-policy.threshold)<=policy.margin[mode][i])) return 'outside';
  const nearby=[];
  for (const row of policy.evidence[mode+'/'+regime(p)] ?? []) {
    const distance=squaredDistance(point,row[0]);
    if (distance<=policy.radius**2) nearby.push([distance,row]);
  }
  nearby.sort((a,b)=>a[0]-b[0]);
  const groups=new Set(),cells=new Set();
  let strict=true;
  for (const [, [,group,cell,good,precise]] of nearby) {
    if (groups.has(group) || cells.has(cell)) continue;
    if (!good) return 'outside';
    groups.add(group);
    cells.add(cell);
    strict=strict && precise;
    if (groups.size===5) return strict ? 'good' : 'caution';
  }
  return 'outside';
}

export function jointPreview(spec, policy) {
  const confirmed = new Set(policy.supported.map(row=>JSON.stringify(row)));
  const vetoed = new Set(policy.refused.map(row=>JSON.stringify(row)));
  const basis = {};
  for (const [mode,f] of Object.entries(spec.residuals)) {
    if (f) basis[mode]=Array.from({length:257},(_,i)=>f.trend[0].map((_,k)=>Math.cos(2*Math.PI*(i/256)*k)));
  }
  const matchesTables = hashes => Object.entries(spec.tables).every(([band,sha])=>hashes?.[band]===sha);
  function predict(d,p,hashes,key,liveNative) {
    if (!key || liveNative===false || vetoed.has(key) || !matchesTables(hashes) || !d || d.model_disabled ||
        d.native_preview_blocked || d.native_passband!=='Johnson:V' || d.atlas_id==='hen2155' ||
        (d.atlas_id==='m31' && d.synthetic!==true && d.model_passband_proxy!==true) ||
        (d.atlas_id==='hen211' && p.hot_atmosphere!=='blackbody')) return null;
    const mode=p.hot_atmosphere;
    if (!spec.models[mode] || p.contact || p.semidetached || p.eccentricity!==0 || (p.omega??90)!==90 ||
        !p.distortion || !p.irradiation || (mode==='tmap_sdO' && (!Number.isFinite(p.hot_loghefrac) ||
        Math.abs(p.hot_loghefrac+.97)>1e-8)) || !withinLimits(spec,p) || geometryPhysicalReason(p)) return null;
    const co=coordinates(p), point=[...co.x,co.ci/(co.r+co.s)];
    if (!spec.support[mode].some(x=>squaredDistance(x,point)<1.5**2)) return null;
    if (liveNative!==true && !confirmed.has(key) && !atmosphereSupported(policy,p)) return null;
    const curve=physicalHotCurve(spec,p,co,undefined,true);
    if (!curve) return null;
    const tier=confidence(policy,p,point,curve.estimatedDepths);
    const f=spec.residuals[mode];
    let flux=curve.model;
    if (f) {
      const correction=coefficients(f,point);
      flux=flux.map((v,j)=>v+correction.reduce((sum,c,k)=>sum+c*basis[mode][j][k],0));
    }
    if (flux.some(v=>!Number.isFinite(v)||v<=0)) return null;
    const sorted=flux.slice(0,-1).sort((a,b)=>a-b);
    const median=(sorted[127]+sorted[128])/2;
    return {phases:curve.phases,model:flux.map(v=>v/median),hotWide:true,jointHot:true,previewConfidence:tier};
  }
  return {predict,matchesTables,refused:key=>vetoed.has(key)};
}

async function verified(name, request) {
  const response=await request(new URL(name,import.meta.url));
  if (!response.ok) throw Error(name+' returned HTTP '+response.status);
  const payload=await new Response(response.body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
  const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',payload)),v=>v.toString(16).padStart(2,'0')).join('');
  if (sha!==fingerprints[name]) throw Error('Joint hot-star fingerprint mismatch for '+name);
  return JSON.parse(new TextDecoder().decode(payload));
}

export async function loadJointHotPreview(request = fetch) {
  const [spec,policy]=await Promise.all([verified('weights.json.gz', request),verified('policy.json.gz', request)]);
  return jointPreview(spec,policy);
}

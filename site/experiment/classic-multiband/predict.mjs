// Browser implementation of classic_multiband/{geometry,regress}.py.
// The first sample is phase -0.5. There is no phase rotation on this grid.
import {overlap} from '../discs.mjs';

const n = 512, tau = 2 * Math.PI;
const phases = Array.from({length:n+1}, (_, j) => j/n - .5);
const cos = phases.map((_, j) => Math.cos(tau*j/n));
const sin = phases.map((_, j) => Math.sin(tau*j/n));

export function family(p) {
  if (p.hot_atmosphere === 'blackbody' || p.hot_atmosphere === 'tmap_sdO') return p.hot_atmosphere;
  return p.contact ? 'contact' : p.semidetached ? 'semi_' + p.donor : 'detached';
}

function normalize(flux) {
  const ordered = flux.slice().sort();
  const median = (ordered[n/2-1] + ordered[n/2]) / 2;
  for (let j = 0; j < n; ++j) flux[j] /= median;
  return flux;
}

function resample(curve) {
  const x = curve?.phases, y = curve?.model;
  if (!x || x.length < 2 || x.length !== y?.length || x.at(-1)-x[0] < 1-1e-8 ||
      !x.every((v,i) => Number.isFinite(v) && (!i || v >= x[i-1])) ||
      !y.every(v => Number.isFinite(v) && v > 0)) return null;
  const out = new Float64Array(n);
  let i = 0;
  for (let j = 0; j < n; ++j) {
    const t = phases[j] - Math.floor(phases[j] - x[0]);
    if (t < x[i]) i = 0;
    while (i < x.length-2 && x[i+1] <= t) ++i;
    const w = Math.min(1, (t-x[i])/(x[i+1]-x[i]));
    out[j] = y[i] + w*(y[i+1]-y[i]);
  }
  return normalize(out);
}

function interp(x, y, t) {
  let i = 0, j = x.length - 1;
  if (t <= x[i]) return y[i];
  if (t >= x[j]) return y[j];
  while (j > i+1) {
    const k = (i+j) >> 1;
    if (x[k] <= t) i = k;
    else j = k;
  }
  return y[i] + (t-x[i])*(y[j]-y[i])/(x[j]-x[i]);
}

function lobe(q) {
  const a = Math.cbrt(q);
  return .49*a*a/(.6*a*a + Math.log1p(a));
}

// Twelve equal-area annuli with the same linear limb profile as the released prior.
function blocked(r, s, temperature) {
  const u = Math.min(.8, Math.max(.22, .64-.15*Math.log(temperature/6000)));
  const intensity = Array.from({length:12}, (_, i) => 1-u+u*Math.sqrt(1-(i+.5)/12));
  const edges = intensity.map((_, i) => r*Math.sqrt((i+1)/12));
  const steps = intensity.map((v, i) => v-(intensity[i+1] ?? 0));
  const norm = intensity.reduce((a,b) => a+b, 0)/12*r*r;
  return d => {
    if (d >= r+s) return 0;
    let loss = 0;
    for (let i = 0; i < 12; ++i) loss += steps[i]*overlap(d, edges[i], s);
    return loss/norm;
  };
}

function describe(p, spec) {
  const t1 = p.primary_teff, t2 = t1*p.temperature_ratio;
  const r = p.radius_primary, s = p.radius_secondary, q = p.mass_ratio, e = p.eccentricity;
  const w = p.omega*Math.PI/180, inc = p.inclination*Math.PI/180;
  const si = Math.sin(inc), ci = Math.cos(inc), sw = Math.sin(w), cw = Math.cos(w);
  const nu = Math.PI/2-w;
  const a0 = 2*Math.atan2(Math.sqrt(1-e)*Math.sin(nu/2), Math.sqrt(1+e)*Math.cos(nu/2));
  const mean0 = a0-e*Math.sin(a0);
  const block1 = blocked(r,s,t1), block2 = blocked(s,r,t2);
  const reflect2 = p.irradiation ? p.hot_efficiency ?? .5 : 0;
  const reflect1 = p.irradiation ? .5 : 0;
  const tidal = p.distortion || p.contact || p.semidetached ? 1.33*si*si : 0;
  const orbit = spec.heating && p.irradiation ? [] : null;
  const tables = [spec.v, spec.target].map(table => {
    const brightness = logT => interp(spec.logT, table, logT);
    const first = brightness(Math.log(t1)), second = brightness(Math.log(t2));
    return {brightness, first, second, weight:Math.exp(second-first)*(s/r)**2, flux:new Float64Array(n)};
  });
  for (let j = 0; j < n; ++j) {
    const mean = mean0 + tau*phases[j];
    let a = mean;
    for (let k = 0; k < 8; ++k) a -= (a-e*Math.sin(a)-mean)/(1-e*Math.cos(a));
    const x = Math.cos(a)-e, y = Math.sqrt(1-e*e)*Math.sin(a);
    const across = x*sw+y*cw, along = x*cw-y*sw;
    const d = 1-e*Math.cos(a), sky = Math.hypot(along, across*ci);
    const lost1 = across >= 0 ? block1(sky) : 0, lost2 = across < 0 ? block2(sky) : 0;
    const lit2 = (1-si*across/d)*.5;
    if (orbit) orbit.push([si*across/d, 1/d-1, lost1, lost2]);
    const day1 = .25*Math.log(t1**4 + .5*reflect1*t2**4*(s/d)**2);
    const day2 = .25*Math.log(t2**4 + .5*reflect2*t1**4*(r/d)**2);
    const tide = tidal*(across**2-along**2)/d**5;
    for (const {brightness, first, second, weight, flux} of tables) {
      const front = 1+(1-lit2)*Math.expm1(brightness(day1)-first);
      const back = 1+lit2*Math.expm1(brightness(day2)-second);
      flux[j] = front*(1-lost1)*(1-tide*q*r**3) + weight*back*(1-lost2)*(1-tide/q*s**3);
    }
  }
  const axis = 4.20828*Math.cbrt(p.primary_mass*(1+q)*p.period**2);
  const logg = 4.438+Math.log10(p.primary_mass/(axis*r)**2);
  const impact = ci*(1-e*e)/((r+s)*(1+Math.abs(e*sw)));
  const contrast = tables[0].second-tables[0].first;
  const heat = Math.log1p(reflect2*(t1/t2)**4*r*r);
  const features = [1.5*Math.min(impact,2), .9*ci, 2.5*(r+s), .65*Math.log(r/s), .55*contrast,
    .45*Math.log(q), .7*r/lobe(1/q)/(1-e), .7*s/lobe(q)/(1-e), .5*Math.log(t1/6300),
    .22*(logg-4), 1.6*e*cw, 1.6*e*sw, .4*p.distortion, .4*p.irradiation, .55*heat,
    p.contact ? .65*p.fillout_factor : 0, p.hot_atmosphere === 'tmap_sdO' ? .15*p.hot_loghefrac : 0];
  return {features, v:normalize(tables[0].flux), target:normalize(tables[1].flux), orbit, table:tables[1]};
}

function regress({centers, count, gamma, weights, bias, scale}, features) {
  const kernel = new Float64Array(count);
  const lower = new Uint8Array(features.length), upper = new Uint8Array(features.length);
  for (let i = 0, offset = 0; i < count; ++i) {
    let d = 0;
    for (let k = 0; k < features.length; ++k) {
      const diff = features[k] - centers[offset++];
      const distance = scale ? diff*scale[k] : diff;
      d += distance*distance;
      if (diff >= 0) lower[k] = 1;
      if (diff <= 0) upper[k] = 1;
    }
    kernel[i] = Math.exp(-gamma*d);
  }
  const coef = bias.slice();
  for (let k = 0, offset = 0; k < coef.length; ++k) {
    let sum = 0;
    for (let i = 0; i < count; ++i) sum += kernel[i]*weights[offset++];
    coef[k] += sum;
  }
  return {coef, outside:lower.includes(0) || upper.includes(0)};
}

// Smooth irradiation response and two eclipse terms. The correction is a log
// ratio to the target-band disc prior. No target curve or observations enter it.
function adjustHeating(p, model, orbit, table, target, flux) {
  const r = p.radius_primary, s = p.radius_secondary, q = p.mass_ratio, e = p.eccentricity;
  const w = p.omega*Math.PI/180, ci = Math.cos(p.inclination*Math.PI/180);
  const t = p.primary_teff, u = t*p.temperature_ratio, ef = p.hot_efficiency ?? .5;
  const {brightness, second, weight} = table;
  const day = brightness(.25*Math.log(u**4 + .5*ef*t**4*r*r));
  const heat = weight*Math.expm1(day-second);
  const amplitude = heat/(1+weight+.5*heat);
  // Retain the circular M 3-1 corridor. Fade in with increasing projected heating.
  const broad = Math.min(1, Math.max(0, e/.08, (t-86000)/12000, (44000-t)/5000,
    (q-.65)/.18, (p.period-.28)/.09, (44-p.inclination)/10, (.45-ef)/.1, Number(!p.distortion)));
  let peak = 0;
  for (const [z] of orbit) peak = Math.max(peak, amplitude*z);
  const strength = Math.min(1, Math.max(0, (peak-model.gate)/.10));
  const mix = flux.some(v => v <= 0) ? 1 : broad*strength;
  if (mix === 0) return;
  const x = [.42*Math.log(t/70000), .6*Math.log(u/6000), .55*Math.log(r/.13), .7*Math.log(s/.2),
    .45*Math.log(ef/.65), .8*(s/lobe(q)-.62), .22*Number(p.distortion),
    .52*Math.log1p(heat), .4*Math.log1p(weight*10),
    p.hot_atmosphere === 'tmap_sdO' ? .14*(p.hot_loghefrac+1) : 0, .65*ci, e*Math.sin(w), e*Math.cos(w)];
  const phi = [1, ...x];
  for (const c of model.centers) {
    let d = 0;
    for (let k=0; k<x.length; ++k) d += (x[k]-c[k])**2;
    phi.push(Math.exp(-model.gamma[0]*d));
  }
  const coef = new Float64Array(12);
  for (let i=0; i<phi.length; ++i) {
    const row = model.weights[i];
    for (let k=0; k<coef.length; ++k) coef[k] += phi[i]*row[k];
  }
  const heated = new Float64Array(n);
  for (let j=0; j<n; ++j) {
    const [z, d, a, b] = orbit[j];
    const h = amplitude;
    const basis = [h*z, h*z*z, h*z**3, h*z**4, h*d, h*d*z, h*d*z*z, h*d*d,
                   .35*a, .35*a*a, .40*b, .40*b*b];
    let correction = 0;
    for (let k=0; k<coef.length; ++k) correction += basis[k]*coef[k];
    heated[j] = target[j]*Math.exp(correction);
  }
  normalize(heated);
  for (let j=0; j<n; ++j) flux[j] = (1-mix)*flux[j] + mix*heated[j];
  normalize(flux);
}

export function predict(spec, controls, classicV) {
  const p = spec.constrain(controls);
  const direct = spec.method === 'direct';
  const base = direct ? null : resample(classicV(p));
  if (!direct && !base) return null;
  const {features, v, target, orbit, table} = describe(p, spec);
  const {coef, outside} = regress(spec, features);
  const flux = new Float64Array(n);
  for (let j = 0; j < n; ++j) {
    let residual = coef[0];
    for (let k = 1; k <= spec.order; ++k) {
      const i = (j*k) % n;
      residual += 2*(coef[k]*cos[i] - (spec.cosine ? 0 : coef[spec.order+k]*sin[i]));
    }
    flux[j] = direct ? target[j] + residual : base[j] + (target[j] - v[j] + residual);
  }
  if (direct) normalize(flux);
  if (direct && orbit) adjustHeating(p, spec.heating, orbit, table, target, flux);
  if (!flux.every(v => Number.isFinite(v) && v > 0)) return null;
  // The 513th point closes the display. It never enters either normalization.
  return {phases, model:[...flux, flux[0]], passband:spec.band, multiband:spec.method,
          outside, omitted:[], previewConfidence:'outside'};
}

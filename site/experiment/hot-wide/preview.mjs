import {regime, wideHot} from './wide-hot.mjs';

const fields = ['inclination', 'period', 'primary_mass', 'mass_ratio', 'radius_primary',
  'radius_secondary', 'primary_teff', 'temperature_ratio', 'hot_efficiency'];

export const jointHotEnabled = () => globalThis.PHOEBE_COLAB_NATIVE?.jointHot === true;

export function supportKey(dataset, p, physical = jointHotEnabled()) {
  if (!dataset || dataset.model_disabled || dataset.native_passband !== 'Johnson:V' ||
      !dataset.atlas_id || !['blackbody', 'tmap_sdO'].includes(p.hot_atmosphere) ||
      p.contact || p.semidetached || p.eccentricity !== 0 || !p.distortion || !p.irradiation) return null;
  const values = fields.map(key => p[key]);
  if (!values.every(Number.isFinite) || !Number.isFinite(p.omega ?? 90)) return null;
  const helium = p.hot_atmosphere === 'tmap_sdO' ? p.hot_loghefrac : null;
  if (p.hot_atmosphere === 'tmap_sdO' && !Number.isFinite(helium)) return null;
  const coordinates = [p.hot_atmosphere, ...values, helium, p.omega ?? 90];
  return JSON.stringify(physical ? coordinates : [dataset.atlas_id, ...coordinates]);
}

export function guardedPreview(spec, policy) {
  const groups = new Set(policy.groups);
  const supported = new Set(policy.supported.map(row => JSON.stringify(row)));
  const refused = new Set(policy.refused.map(row => JSON.stringify(row)));
  if (JSON.stringify(fields) !== JSON.stringify(policy.fields)) throw Error('Unknown native support coordinates');
  function matchesTables(hashes) {
    return Object.entries(spec.tables).every(([band, sha]) => hashes?.[band] === sha);
  }
  return {
    matchesTables,
    refused(key) { return refused.has(key); },
    predict(dataset, p, hashes, key, nativeSupport) {
      if (!key || nativeSupport === false || refused.has(key) || !matchesTables(hashes)) return null;
      const curve = wideHot(spec, dataset, p, hashes);
      if (!curve) return null;
      const group = [dataset.atlas_id, p.hot_atmosphere, regime(p)].join('/');
      if (!groups.has(group) || !(supported.has(key) || nativeSupport === true)) {
        curve.previewConfidence = 'outside';
      }
      return curve;
    }
  };
}

async function unpack(name, request) {
  const response = await request(new URL(name, import.meta.url));
  if (!response.ok) throw Error(name + ' returned HTTP ' + response.status);
  return new Response(response.body.pipeThrough(new DecompressionStream('gzip')));
}

export async function loadHotWidePreview(request = fetch) {
  if (jointHotEnabled()) {
    const {loadJointHotPreview} = await import('./joint/preview.mjs');
    return loadJointHotPreview(request);
  }
  const [model, policy] = await Promise.all([
    unpack('candidate.json.gz', request).then(response => response.arrayBuffer()),
    unpack('native-support.json.gz', request).then(response => response.json())
  ]);
  const hash = await crypto.subtle.digest('SHA-256', model);
  const hex = Array.from(new Uint8Array(hash), v => v.toString(16).padStart(2, '0')).join('');
  if (hex !== policy.candidate_sha256) throw Error('Wide hot-star model fingerprint mismatch');
  return guardedPreview(JSON.parse(new TextDecoder().decode(model)), policy);
}

// Read the frozen NumPy archives without converting their float64 coefficients.
// Only the verified np.savez_compressed files in this manifest are supported.
import {methodsFor} from './availability.mjs';
const decoder = new TextDecoder();

async function fetchAsset(name, request = fetch) {
  const response = await request(new URL(name, import.meta.url));
  if (!response.ok) throw Error(name + ' unavailable (' + response.status + ')');
  return response;
}

export async function verified(name, manifest, request) {
  const expected = manifest.sha256[name];
  if (!expected) throw Error('No model for this band and geometry');
  const buffer = await (await fetchAsset(name, request)).arrayBuffer();
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', buffer));
  if (Array.from(digest, b => b.toString(16).padStart(2, '0')).join('') !== expected)
    throw Error('Incorrect checksum for ' + name);
  return buffer;
}

export async function tensors(buffer, names) {
  const zip = new DataView(buffer), end = buffer.byteLength - 22;
  if (zip.getUint32(end, true) !== 0x06054b50) throw Error('Invalid model archive');
  const entries = new Map();
  let pos = zip.getUint32(end + 16, true);
  for (let i = 0; i < zip.getUint16(end + 10, true); i++) {
    if (zip.getUint32(pos, true) !== 0x02014b50 || zip.getUint16(pos + 10, true) !== 8)
      throw Error('Unsupported preview compression');
    const length = zip.getUint16(pos + 28, true), size = zip.getUint32(pos + 20, true);
    const local = zip.getUint32(pos + 42, true);
    const name = decoder.decode(new Uint8Array(buffer, pos + 46, length));
    const offset = local + 30 + zip.getUint16(local + 26, true) + zip.getUint16(local + 28, true);
    entries.set(name, new Uint8Array(buffer, offset, size));
    pos += 46 + length + zip.getUint16(pos + 30, true) + zip.getUint16(pos + 32, true);
  }
  return Promise.all(names.map(async name => {
    const entry = entries.get(name + '.npy');
    if (!entry) throw Error('Missing ' + name);
    const stream = new Blob([entry]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
    const raw = await new Response(stream).arrayBuffer();
    const n = new DataView(raw).getUint16(8, true);
    const header = decoder.decode(new Uint8Array(raw, 10, n));
    // Each weights matrix is column-major. Centers and the brightness cube are row-major.
    if (!header.includes("'descr': '<f8'") || header.includes("'fortran_order': True") !== name.endsWith('_weights'))
      throw Error('Incompatible tensor layout for ' + name);
    return new Float64Array(raw, 10 + n);
  }));
}

export async function openRuntime() {
  const manifest = await (await fetchAsset('manifest.json')).json();
  const [[logT, logI], {instance}] = await Promise.all([
    verified('brightness.npz', manifest).then(buf => tensors(buf, ['log_t', 'log_i'])),
    verified('roche.wasm', manifest).then(buf => WebAssembly.instantiate(buf, {}))
  ]);
  const roche = instance.exports;
  roche.__wasm_call_ctors();
  const shape = roche.malloc(24);
  function constrain(p) {
    const q = p.mass_ratio;
    if (p.contact) {
      if (!roche.contact_shape(q, p.fillout_factor, shape)) throw Error('Contact geometry unavailable');
      const [radius_primary, radius_secondary] = new Float64Array(roche.memory.buffer, shape, 2);
      return {...p, radius_primary, radius_secondary};
    }
    if (p.semidetached) {
      const radius = roche.critical_radius(p.donor === 'primary' ? q : 1 / q, 0);
      return {...p, ['radius_' + p.donor]:radius};
    }
    return p;
  }
  async function load(family, band, method, request) {
    const index = manifest.bands.indexOf(band);
    if (index < 0 || !['direct', 'corrected'].includes(method) || (!index && method === 'corrected'))
      throw Error('Unknown multiband model');
    if (!methodsFor(band, family).includes(method) ||
        (index >= 13 && !manifest.validated?.[band]?.[family]?.includes(method)))
      throw Error('Preview method unavailable for this filter, geometry and atmosphere');
    const name = family + '--' + band.replace(':', '_') + '.npz';
    const extra = name.replace('.npz', '-heating.json');
    const [data, heatingData] = await Promise.all([
      verified(name, manifest, request),
      method === 'direct' && manifest.sha256[extra] ? verified(extra, manifest, request) : null
    ]);
    const scaled = method === 'direct' && manifest.direct_kernels.includes(name);
    const [centers, tuning, bias, weights, scale] = await tensors(data,
      ['centers', method + '_tuning', method + '_bias', method + '_weights', ...(scaled ? ['direct_scale'] : [])]);
    if (scaled && (scale.length !== 17 || !scale.every(v => v > 0 && Number.isFinite(v))))
      throw Error('Invalid Direct kernel scales');
    const [gamma, , order] = tuning;
    const cosine = family === 'contact' || family.startsWith('semi_');
    const count = centers.length / 17;
    if (!Number.isInteger(count) || bias.length !== 1 + order * (cosine ? 1 : 2) ||
        weights.length !== count * bias.length || logI.length !== 2 * manifest.bands.length * logT.length)
      throw Error('Invalid multiband dimensions');
    const table = i => {
      const start = ((family === 'blackbody' || family === 'tmap_sdO' ? manifest.bands.length : 0) + i) * logT.length;
      return logI.subarray(start, start + logT.length);
    };
    let heating;
    if (heatingData) {
      heating = JSON.parse(decoder.decode(heatingData));
      if (heating.family !== family || heating.band !== band || heating.centers.length !== 72 ||
          heating.centers.some(row => row.length !== 13) || heating.weights.length !== 86 ||
          heating.weights.some(row => row.length !== 12)) throw Error('Invalid Direct heating model');
    }
    return {centers, gamma, order, bias, weights, count, cosine, method, band, heating, scale,
            logT, v:table(0), target:table(index), constrain};
  }
  return {load};
}

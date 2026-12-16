// The selector and coefficient files are frozen at the pre-test selection lock.
import {predict} from './model.mjs';

const phases = Array.from({length:257}, (_, index) => index / 256 - .5);

async function asset(name, request = fetch) {
  const response = await request(new URL(name, import.meta.url));
  if (!response.ok) throw new Error(name + ' returned HTTP ' + response.status);
  return response;
}

export async function loadOrdinaryPreview(request) {
  const lock = await (await asset('selection-lock.json')).json();
  const labels = [...new Set(Object.values(lock.selected).map(rule => rule.label))];
  const models = new Map(await Promise.all(labels.map(async label => {
    const response = await asset('candidate-' + label + '.json.gz', request);
    const stream = response.body.pipeThrough(new DecompressionStream('gzip'));
    const spec = await new Response(stream).json();
    if (spec.label !== label || !spec.modes) throw new Error('Unexpected ordinary-binary coefficients');
    return [label, spec];
  })));

  return (p, shipped) => {
    if ((p.contact || p.semidetached) && (p.eccentricity !== 0 || (p.contact && p.semidetached))) return null;
    const mode = p.contact ? 'contact' : p.semidetached ? 'semi_' + p.donor : 'detached';
    const rule = lock.selected[mode];
    if (!rule) return null;
    const [policy, distanceLimit] = rule.policy;
    const displayed = shipped?.model?.length && shipped.model.every(Number.isFinite);
    const flagged = ['outside', 'caution'].includes(shipped?.previewConfidence) ||
      !!(shipped?.omitted?.length || shipped?.primaryMassHeld);
    if (displayed && (policy === 'fill' || !flagged)) return null;
    const guess = predict(models.get(rule.label), mode, p);
    if (!guess || guess.distance > distanceLimit) return null;
    return {phases, model:guess.flux, ordinaryPreview:true, previewConfidence:'outside',
      surfaceMode:'ordinary-binary preview', omitted:[]};
  };
}

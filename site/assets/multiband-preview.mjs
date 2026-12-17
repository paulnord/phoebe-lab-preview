import {loadGrazing, applyGrazing, correctionRegion} from '../experiment/classic-multiband/grazing.mjs';
import {grazingModels} from '../experiment/classic-multiband/grazing-models.mjs';
import {previewDownload} from './preview-download.mjs';
import {methodsFor} from '../experiment/classic-multiband/availability.mjs';
import {family, predict} from '../experiment/classic-multiband/predict.mjs';
import {openRuntime} from '../experiment/classic-multiband/load.mjs';

// A slow response from a previous slider geometry or filter may warm the cache,
// but only the current selection is allowed to trigger a redraw.
export function multibandPreview(redraw, progress) {
  const cache = new Map();
  let runtime, active, message = '', tryDirect = false;
  function prepare(p, band, method, retry=false) {
    const group = family(p);
    const key = [group, band, method].join('/');
    if (key === active?.key && !(retry && active.failed)) return active;
    if (!cache.has(key)) {
      runtime ??= openRuntime().catch(error => {runtime = null; throw error;});
      const entry = previewDownload(async request => {
        const [base, grazing] = await Promise.all([
          (await runtime).load(group, band, method, request),
          group==='detached' && method==='direct' ? loadGrazing(band,request) : null
        ]);
        return {base, grazing};
      }, progress, retry);
      entry.key = key;
      cache.set(key, entry);
      entry.promise.then(() => {
        if (entry.failed && cache.get(key) === entry) cache.delete(key);
        if (active === entry) redraw();
      });
    }
    active = cache.get(key);
    cache.delete(key);
    cache.set(key, active);
    if (cache.size > 6) cache.delete(cache.keys().next().value);
    return active;
  }
  return {
    prepare,
    reset() {active = null; message = ''; tryDirect = false;},
    canTryDirect() {return tryDirect;},
    reason() {return message;},
    curve(p, band, method, classicV) {
      prepare(p, band, method);
      tryDirect = false;
      message = active.failed ? 'Preview files unavailable' : 'Loading experimental preview…';
      if (!active.value) return null;
      message = 'Preview unavailable for these settings';
      try {
        if(!grazingModels[band] && correctionRegion(p)){
          message='Grazing preview unavailable · native only';
          return null;
        }
        const curve = predict(active.value.base, p, controls => {
          const base = classicV(controls);
          if (!base) {
            tryDirect = methodsFor(band, family(p)).includes('direct');
            message = tryDirect ? 'Classic V unavailable · try Direct' : 'Classic V unavailable · native only';
          }
          return base;
        });
        return method==='direct' ? applyGrazing(curve,p,active.value.grazing) : curve;
      } catch (err) {
        console.warn('Multiband prediction unavailable', err);
        return null;
      }
    }
  };
}

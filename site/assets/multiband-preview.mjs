import {methodsFor} from '../experiment/classic-multiband/availability.mjs';
import {family, predict} from '../experiment/classic-multiband/predict.mjs';
import {openRuntime} from '../experiment/classic-multiband/load.mjs';

// A slow response from a previous slider geometry or filter may warm the cache,
// but only the current selection is allowed to trigger a redraw.
export function multibandPreview(redraw) {
  const cache = new Map();
  let runtime, active, message = '';
  function prepare(p, band, method, retry=false) {
    const group = family(p);
    const key = [group, band, method].join('/');
    if (key === active?.key && !(retry && active.failed)) return;
    if (!cache.has(key)) {
      runtime ??= openRuntime().catch(error => {runtime = null; throw error;});
      const entry = {key};
      cache.set(key, entry);
      runtime.then(r => r.load(group, band, method)).then(spec => {
        entry.spec = spec;
        if (active === entry) redraw();
      }, error => {
        console.warn('Multiband preview unavailable', error);
        entry.failed = true;
        if (cache.get(key) === entry) cache.delete(key);
        if (active === entry) redraw();
      });
    }
    active = cache.get(key);
    cache.delete(key);
    cache.set(key, active);
    if (cache.size > 6) cache.delete(cache.keys().next().value);
  }
  return {
    prepare(p, band, method) {prepare(p, band, method, true);},
    reset() {active = null; message = '';},
    reason() {return message;},
    curve(p, band, method, classicV) {
      prepare(p, band, method);
      message = active.failed ? 'Preview files unavailable' : 'Loading experimental preview…';
      if (!active.spec) return null;
      message = 'Preview unavailable for these settings';
      try {
        return predict(active.spec, p, controls => {
          const base = classicV(controls);
          if (!base) message = methodsFor(band, family(p)).includes('direct')
            ? 'Classic V unavailable · try Direct' : 'Classic V unavailable · native only';
          return base;
        });
      } catch (err) {
        console.warn('Multiband prediction unavailable', err);
        return null;
      }
    }
  };
}

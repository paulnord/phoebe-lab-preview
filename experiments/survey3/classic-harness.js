// Appended in memory to the pinned workbench module for cold-start prediction.
const [ordinary, hot, semiData] = await Promise.all([
  import('../experiment/ordinary/preview.mjs').then(m => m.loadOrdinaryPreview()),
  loadHotWidePreview(),
  fetch(new URL('../experiment/semi-radius.json', import.meta.url)).then(r => r.json())
]);
ordinaryPredictor = ordinary;
hotWidePreview = hot;
predictSemiRadius = makeSemiRadiusPredictor(semiData);
globalThis.classicReady = () => Boolean(predictGrazing && predictLongContact && predictBlackbodyRange &&
  predictPrimaryDonor && predictCatalogRange && predictObservedRange && predictKicSurface &&
  predictPrimaryTemperature && predictEccentricSweep && eccentricSweepSpec && predictNear &&
  nearRocheReference && predictBroad && predictTemperature && predictSurface && predictRegional &&
  predictDisplay && predictContact && predictContactRange && predictSemi && predictLiteratureLocal);
globalThis.classicBatch = rows => rows.map(parameters => {
  state.parameters = {...DEFAULTS, ...parameters};
  state.fileDefaults = {...DEFAULTS};
  // A synthetic V dataset selects the physical hot branch. No stored or observed curve is supplied.
  state.dataset = {x:[], y:[], x_kind:'phase', y_kind:'flux', native_passband:'Johnson:V',
    atlas_id:'synthetic-panel', synthetic:true};
  const curve = approximateView();
  state.dataset = null;
  if (!curve) return {reason:unphysicalReason() || 'outside Classic support'};
  const x = Array.from(curve.phases), y = Array.from(curve.model);
  if (x.length !== y.length || x.length < 2 || x[x.length-1]-x[0] < 1-1e-8 ||
      !x.every((v,j) => Number.isFinite(v) && (!j || v >= x[j-1])) ||
      !y.every(v => Number.isFinite(v) && v > 0)) return {reason:'invalid Classic curve'};
  return {phase:x, flux:y, tier:previewTier(curve), route:curve.surfaceMode ||
    (curve.jointHot ? 'joint hot' : curve.ordinaryPreview ? 'ordinary' : 'shipped')};
});

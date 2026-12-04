# PHOEBE Lab for Colab

**[Open v0.1.0 in Google Colab](https://colab.research.google.com/github/paulnord/phoebe-lab-preview/blob/33c8c6aad3a237d5c99fc6ce271d741ba235425b/notebooks/PHOEBE-Lab-Fit-and-Timing.ipynb)** · [Download the notebook](https://raw.githubusercontent.com/paulnord/phoebe-lab-preview/33c8c6aad3a237d5c99fc6ce271d741ba235425b/notebooks/PHOEBE-Lab-Fit-and-Timing.ipynb)

PHOEBE Lab is an interactive workbench for exploring how orbital and stellar parameters change eclipsing-binary light curves. Choose **Runtime → Run all** with a CPU runtime, then use an example or **Load data** to import observations.

## v0.1.0 · 2026-12-04 · first public release

- Detached, semi-detached, and contact models, with approximate slider previews where supported.
- Native PHOEBE Compute and Fit in the Colab Python runtime. File-specific Reset and inclination-only fitting are available.
- Light-curve and supported radial-velocity comparison tools. The radial-velocity panel is a comparison, not a joint light-curve/RV fit.
- Extra preview samples for supported narrow or grazing detached eclipses. Red previews are guides, not guarantees of precision.

**Scope.** Designed for teaching and interactive fitting. The native light-curve model uses Johnson V. If you load TESS or Kepler observations, treat the comparison as approximate. A visual fit does not establish geometry, component masses, or parameter uncertainties.

**Reproducibility.** This notebook pins [workbench source `76ba6f9`](https://github.com/paulnord/phoebe-lab-preview/tree/76ba6f9a07254d441ca5e70d8f097e2b9f74aa62) and PHOEBE 2.5.4. Colab's Python runtime and transitive package versions are not fixed. Unbundled optional static assets can be served from the public site; Compute and Fit do not use that fallback.

## Version policy

- Links above use an exact commit. Do not overwrite a published version. Create a new `release/colab-vX.Y.Z` branch and make a new pinned link for each release.
- Patch (`0.1.1`): fixes and wording changes without a deliberate compatibility break.
- Minor (`0.2.0`): new features, preview models, or a change to predictions worth calling out. Major (`1.0.0` or later): incompatible workflow or session format changes once the project is ready for a stable interface.
- Keep experiments on the [development branch](https://github.com/paulnord/phoebe-lab-preview/tree/fit-and-timing-preview). Before moving the public link, record the engine revision and test launch, data import, and a native calculation. Report preview coverage separately from physical fit quality.

[Repository license](LICENSE)

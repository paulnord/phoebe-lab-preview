# Examples picker (v0.2.0 development)

The Examples button opens grouped choices: Geometry demos,
Observed binaries, and Hot compact binaries (native Colab only). Expand
a target or data source to see its variants. Choosing a row does not change
the current dataset; select Load example when ready.

Geometry demos are simulated Johnson V data: six detached (including the
default Detached eclipsing binary), two semi-detached (one per Roche-lobe
donor), and two contact (mass ratios 0.75 and 0.50 with the same inclination
and fill-out). Regenerate the semi-detached and contact datasets with
`python tools/generate_geometry_demos.py JOHNSON_V_FITS BOLOMETRIC_FITS`
under PHOEBE 2.5.4. The affected passband fingerprints and truth are saved
with each file.

The original loader keys and deep links are retained. The three Kepler KIC
4544587 entries share one target. The G283.7 published V and calibrated local
starting settings remain distinct, even though they use the same observations.
Hot-star rows distinguish observations-only filters and Johnson V proxies.
Synthetic hot-star controls are kept as regression fixtures and can still be
opened from existing direct links, but are not listed in the picker. The
optional G283.7 preview preset still requires matching passband fingerprints.

Browser integration: `python tests/grouped_examples_browser.py`.

### Additional observed hot binaries

- **Th 3-15:** [OGLE-IV Cousins I](https://www.astrouw.edu.pl/ogle/ogle4/OCVS/blg/short_period_ecl/phot/I/OGLE-BLG-ECL-000009.dat), 396 magnitudes and formal uncertainties, and two MAST Kepler/K2 PDCSAP time series (Campaign 11a: 1,043; 11b: 2,012) for EPIC 251248559. K2 uses the [Jacoby et al. orbital period](https://doi.org/10.1093/mnras/stab2045) and its own display epoch and normalization. K2 exposures are long relative to the period and the aperture is strongly diluted; these datasets are intentionally separate from OGLE.
- **PHR J1040−5417:** 46 quality-selected [Gaia DR3 G epochs](https://www.cosmos.esa.int/web/gaia/dr3) for source 5353877945092382336. Phase zero is illustrative, not an observed eclipse time. The overlapping DR2 release is not a second independent light curve.

The OGLE I and Gaia G light curves include saved, matched-passband PHOEBE 2.5.4 starter curves, not published parameter solutions or live fits. The model assumptions are in each example’s Dataset details. The Gaia points do not constrain the depth of the illustrative eclipse. The saved curves retain their original brightness scale relative to the measurements, and can be toggled in Plot settings; changing the folding period or epoch hides the overlay. The K2 light curves remain observations only: no smearing/dilution model has been applied. No raw images or spectra are bundled.

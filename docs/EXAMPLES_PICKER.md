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

The OGLE I and Gaia G examples run a detached native PHOEBE 2.5.4 blackbody calculation when loaded and when a slider is released. Both stars are modeled as blackbodies with manual limb darkening in the observed band. PHOEBE fetches the two small official blackbody tables on first use, without changing the Johnson V startup. The trial parameters are in Dataset details. A saved starter can show while the first native run is pending; it is not a published solution. The Gaia points do not constrain the depth of the model eclipse. Automatic fitting and instant previews are not available in these bands. The K2 light curves remain observations only: no smearing/dilution model has been applied. No raw images or spectra are bundled.

### Model and observed passbands

**Surface physics → Model passband** changes the calculated filter, not the
observations. Examples start with their supported matched band or their existing
labeled proxy. Choose the observed filter separately when loading a text curve.
If the chosen band cannot be calculated for the current atmosphere, no curve is
substituted. The native development notebook offers [ten model filters](INSTANT_PREVIEW.md#ten-passband-previews-in-dev-020)
for the standard, blackbody and TMAP families. The V693 Cas example opens
in TESS. Imported curves in these filters start in their declared band.
The OGLE I and Gaia DR3 G options
require a native detached two-blackbody preset (the two matched examples, or imported OGLE I/Gaia G data with hot blackbody selected). Switching filters keeps both stellar atmospheres and bolometric gravity brightening fixed; the trial limb-darkening coefficient can depend on filter. The header and printout label cross-filter
comparisons. The band-specific blackbody settings use trial manual limb
darkening; they are not measurements for newly imported binaries. The K2
examples remain observations-only until exposure averaging and dilution are
modeled.

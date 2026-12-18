# Examples picker (v0.2.6 development)

Select **Examples** to browse **Compare filters**, **Geometry demos**, **Observed binaries**, and **Hot compact binaries**. Native Colab shows all four sections; the standalone browser omits Compare filters and Hot compact binaries. Observations are grouped by target, including hot compact binaries with only one observation. Geometry is shown on the ordinary observed rows. Expand a group, select a row, then choose **Load example**. Browsing alone leaves the current dataset and model in place.

### Compare filters

All 21 rows show the same simulated detached binary (6,300 K and 4,095 K) listed alphabetically by filter name, with the effective wavelength shown separately. Each miniature spans one orbit from phase −0.25 on a common flux scale. The two percentages give the light lost at phases 0 and 0.5 relative to the median in that band. Try **Johnson U** and **Johnson J**. The cooler star contributes more of the total light in J, so its eclipse is much easier to see.

These eight additions use native PHOEBE 2.5.4. Their effective wavelengths and eclipse depths for this example are shown below. The Sloan filters use the unprimed SDSS responses. The INT/WFC rows in [Ou 5](#ou-5) use their own instrument tables.

| Filter | Effective wavelength | Light lost at phase 0 | Light lost at phase 0.5 |
|---|---:|---:|---:|
| SDSS u | 356 nm | 72.45% | 0.73% |
| Cousins R | 650 nm | 64.50% | 7.96% |
| SDSS i | 750 nm | 62.32% | 10.10% |
| INT/WFC i | 768 nm | 61.97% | 10.45% |
| SDSS z | 896 nm | 59.95% | 12.65% |
| 2MASS J | 1241 nm | 55.97% | 17.73% |
| 2MASS H | 1651 nm | 49.83% | 25.97% |
| 2MASS Ks | 2166 nm | 48.40% | 27.76% |

Loading a row selects both the simulated data and the matching native model passband. The preloaded data use 256 instantaneous phases, even for Kepler, with no added noise or uncertainties. They compare relative flux within each band. Absolute colors cannot be inferred. The live model uses the selected mesh resolution, so small residuals are expected in Preview quality.

For an inclination recovery check, change the starting inclination from 87.5° to 86.8°, select **Refined**, set **Model phases per fit trial** to **513 · full resolution** and choose **Fit inclination only**. Cousins R and SDSS u, i and z recovered the simulated inclination to within 0.01°. For 2MASS J, H, Ks and INT/WFC i, 513 trial phases recovered 87.5° within 0.005°. At 129 trial phases these four results ranged from 87.593° to 87.607°. The finer grid samples all 256 example phases directly. These checks use noiseless synthetic curves.

Add missing examples with `python tools/generate_filter_examples.py` or rebuild the entire file with `python tools/generate_filter_examples.py --all` under PHOEBE 2.5.4 with the Dev 0.2 tables in `PHOEBE_PBDIR`. The file records the generating parameters, mesh, phase grid and passband fingerprints. Native deep links use the lower-case passband key with a hyphen, for example `?example=filter-johnson-j`.

For measured curves, open **Observed binaries → SZ Herculis**. Johnson B/V and Cousins R/I share one starting geometry and ephemeris. Each uses the original observation times for its filter. See the [photometry notes](../site/examples/OBSERVATIONS.md#semi-detached-sz-herculis).

### Geometry and other examples

Try **Detached → Grazing eclipse · mesh comparison**. The saved Johnson V flux uses 8,000 triangles per star. Compare the residuals at 1,000 triangles and after using the refinement button. See the [mesh guide](GRAZING_MESH.md).

The simulated Johnson V examples include seven detached systems (including the
default Detached eclipsing binary), two semi-detached (one per Roche-lobe
donor), and two contact (mass ratios 0.75 and 0.50 with the same inclination
and fill-out). Regenerate the semi-detached and contact datasets with
`python tools/generate_geometry_demos.py JOHNSON_V_FITS BOLOMETRIC_FITS`
under PHOEBE 2.5.4. The affected passband fingerprints and truth are saved
with each file.

The original loader keys and deep links are retained. The three Kepler KIC
4544587 entries share one target. The G283.7 published V and calibrated local
starting settings remain distinct, even though they use the same observations.
The hot-star menu identifies approximate filter matches and editable trial models.
Synthetic hot-star controls are kept as regression fixtures and can still be
opened from existing direct links, but are not listed in the picker. The
optional G283.7 preview preset still requires matching passband fingerprints.

Browser integration: `python tests/grouped_examples_browser.py`.

### Additional measured examples

These rows include editable trial models, not reproduced published fits. In Colab each opens in its observed passband; standalone mode only computes Johnson V. The data and ephemerides are unchanged.

- **V1128 Tau:** Johnson B (555), Johnson V (690) and Cousins R (617); matched-band native models start from the same documented geometry. [Published CCD photometry](https://doi.org/10.1088/0004-6256/148/6/126).
- **KW Per:** Johnson U/B/V, near-contact with an editable secondary-donor trial based on [Gális et al., Table 5](https://doi.org/10.1051/0004-6361:20010681); phases are the original [published phase columns](https://vizier.idia.ac.za/viz-bin/asu-tsv?-source=J/A%2BA/373/950/table4&-out.all=1&-out.max=unlimited), without invented times.
- **AB Cas and AS Eri:** matched TESS SPOC aperture-photometry samples, each displaying every fourth accepted quality-zero measurement across the sector. Phase alignment uses each example's documented ephemeris. The trials do not model stellar pulsations. AS Eri starts at q=0.14 because the [published q≈0.105](https://doi.org/10.1093/mnras/stac289) is below the Lab's supported range.
- **2MASS J01542930+0053266:** detached system with near-infrared [2MASS calibration J/H/Ks](https://doi.org/10.26131/IRSA106) and optical SDSS Stripe 82 bands. The archive labels are retained; 2MASS J is not Johnson J. The detached trial uses the stellar scale of [Becker et al.](https://arxiv.org/abs/0801.4474).
- **SDSS J001641.03−000925.2:** short-period contact candidate with SDSS u/g/r/i/z. The [Stripe 82 archive](https://faculty.washington.edu/ivezic/sdss/catalogs/S82variables.html) supplies photometry and measurement errors. Display times assume the archive's MJD is UTC and are not precision eclipse timings. The contact trial uses the mass scale of [Davenport et al.](https://arxiv.org/abs/1206.6056).

### Additional observed hot binaries

- **Th 3-15:** [OGLE-IV Cousins I](https://www.astrouw.edu.pl/ogle/ogle4/OCVS/blg/short_period_ecl/phot/I/OGLE-BLG-ECL-000009.dat), 396 magnitudes and formal uncertainties, and two MAST Kepler/K2 PDCSAP time series (Campaign 11a: 1,043; 11b: 2,012) for EPIC 251248559. K2 uses the [Jacoby et al. orbital period](https://doi.org/10.1093/mnras/stab2045) and its own display epoch and normalization. K2 exposures are long relative to the period and the aperture is strongly diluted; these datasets are intentionally separate from OGLE.
- **PHR J1040−5417:** 46 quality-selected [Gaia DR3 G epochs](https://www.cosmos.esa.int/web/gaia/dr3) for source 5353877945092382336. The same source also provides 47 BP and 48 RP observations with an editable detached hot-primary trial (blackbody primary, CK2004 companion). Phase zero is illustrative, not an observed eclipse time. The overlapping DR2 release is not a second independent light curve.

The OGLE I and Gaia G examples run a detached native PHOEBE 2.5.4 blackbody calculation when loaded and when a slider is released. Both stars are modeled as blackbodies with manual limb darkening in the observed band. PHOEBE fetches the two small official blackbody tables on first use, without changing the Johnson V startup. The trial parameters are in Dataset details. A saved starter can show while the first native run is pending; it is not a published solution. The Gaia points do not constrain the depth of the model eclipse. Automatic fitting and instant previews are unavailable for these two-blackbody presets. Each K2 trial borrows the stellar parameters of the OGLE model, keeps its own period and epoch, and uses a Kepler response averaged over 29.4 minutes. Aperture dilution remains unmodeled. No raw images or spectra are bundled.

### Editable hot-star trials

The eleven additional trial models preserve the observation filter, measurement arrays, and original timing. The model filter can be changed independently. The photometry and trial curve support shape comparisons. Their residuals also reflect filter differences and instrumental effects. Use **Dataset details** to see the assumptions for each example.

| Observation | Initial model filter | Trial assumptions |
|---|---|---|
| Abell 63, JKT I | Cousins I | Blackbody primary because the initial TMAP model exceeds the grid |
| G283.7, Bessell B and R, Gunn i | Johnson B, Cousins R, SDSS i | Archived starting values |
| Hen 2-11, Gunn i | SDSS i | Blackbody primary at the archived temperature |
| Hen 2-155, Hβ continuum | SDSS g | Broad-band approximation. A detached secondary with R₂/a = 0.22 and T₂ = 4,000 K fits the Roche and CK2004 limits. The published parameters are retained separately. |
| Ou 5, mixed g, r and i | SDSS g, r and i | Multiple instruments, individual exposures unavailable |
| Th 3-15, K2 campaigns 11a and 11b | Kepler / K2 | OGLE binary with two blackbodies, K2 ephemeris and a 29.4-minute average |

### Model and observed passbands

**Surface physics → Model passband** changes the calculated filter and preserves the loaded observations. Examples start with their supported matched band or their existing
labeled proxy. Choose the observed filter separately when loading a text curve.
If the chosen band cannot be calculated for the current atmosphere, no curve is
substituted. The development notebook offers 21 general model filters. For Cousins R and SDSS u, i and z, the [validated previews](filters-20261216/optical/README.md#development-availability) depend on geometry and atmosphere. The app chooses the instant preview automatically. Direct is the first choice in each band; unsupported settings use native PHOEBE. Release a slider to recalculate with native PHOEBE. The first calculation downloads and verifies a missing catalog table. Each contains blackbody, CK2004 and TMAP sdO data.

[INT/WFC i and 2MASS J, H and Ks](filters-20261216/infrared/README.md) use bundled atmosphere tables. Select Johnson J separately for the Johnson response.
The V693 Cas example opens in TESS. Imported curves in these filters start in their declared band.
The Th 3-15 OGLE I and PHR J1040−5417 Gaia G presets start with two blackbodies.
A CK2004 companion enables experimental previews where its atmosphere table covers the star.
The Th 3-15 starting secondary is outside that range. The KIC 4544587 examples include a 29.4-minute average. The Th 3-15 K2 trials use the same averaging duration.
The header and printout label cross-filter comparisons. Fitting requires matching filters.

### Ou 5

Open **Examples → Hot compact binaries → Ou 5**, choose an **INT/WFC** row, then select **Load example**. Each row loads its own measurements and passband. Reset restores the saved model. The mixed-instrument rows open separately with SDSS trial curves. They keep their own source rows and have no WFC exposure correction.

To try a different passband, keep the WFC observations loaded and change **Surface physics → Model passband**. The original heating efficiency stays fixed. **Shape only** means that the observed and modeled filters differ. Automatic fitting stays disabled for hot primaries.

With the matching filter selected, drag **Inclination** between 77.1° and 87.1° and adjust either radius, mass ratio, primary mass, temperatures, period, heating, helium abundance or small eccentricity. The [local preview](filters-20261216/ou5.md) interpolates native calculations near the preset. Release for the full native exposure comparison. If a slider goes outside the preview range, the legend gives the relevant limit. With a different model filter, the earlier inclination samples remain available from 79.1° to 85.1° at the preset physical settings.

| INT/WFC filter | Exposures | Effective heating | Weighted RMS (mag) |
|---|---:|---:|---:|
| g | 64 | 0.67 | 0.02758 |
| r | 67 | 0.78 | 0.01764 |
| i | 93 | 0.97 | 0.02011 |

These are fixed-parameter shape comparisons based on [Jones et al. (2022), Table 2](https://arxiv.org/html/2112.09505#S3). Each band includes two probable WFC survey exposures in addition to the targeted observations. Matching the [ING logs](https://www.ing.iac.es/astronomy/observing/inglogs.php) identified 156 WHT/ACAM measurements in the same published series. Those points use a different instrument response and are excluded here.

The model uses [INT/WFC throughput curves](https://www.ing.iac.es/astronomy/instruments/wfc/performance.html#throughput), photon weighting, a TMAP sdO primary with trial helium abundance log₁₀(He) = −0.97 and a CK2004 secondary. Band-dependent heating approximates line emission. The high r and i coefficients exceed PHOEBE’s usual guidance for cool convective stars. Each comparison adjusts one magnitude offset using inverse-variance weights outside eclipse (0.07 < |phase| < 0.43). Absolute colors cannot be inferred from those offsets.

The starting curve has 5,201 phases and a target of 6,000 triangles per star. For residuals, PHOEBE fluxes are averaged at 15 Gauss–Legendre nodes across each logged exposure. Editing a parameter runs native PHOEBE with five nodes and 600 triangles per star, or 15 nodes and 1,500 triangles for a refined calculation. Edits can take tens of seconds. The graph and curve CSV show the instantaneous model. The parameter export records the exposure durations and source rows. The [manifest](../site/engine/ou5/manifest.json) identifies the WFC, bolometric and reference files by SHA-256. The custom atmosphere grids cover the neighborhood of this binary. Extrapolation is disabled.

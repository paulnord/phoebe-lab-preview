# Comparing a grazing eclipse in PHOEBE Lab

Version 0.2.6 builds on the 0.2.5 development tip `11eecaf`. The mesh study evaluated the underlying preview files at `7955d72`. Run `python tools/serve_mesh_lab.py --open` in an environment with native PHOEBE 2.5.4, SciPy and the Lab passband tables. Set `PHOEBE_PBDIR` before launch if the tables are in a separate directory. The launcher uses the existing native bridge on loopback. No notebook edits are required.

## Try the mesh comparison

1. Choose **Examples → Geometry demos → Detached → Grazing eclipse · mesh comparison**. The same system opens at `?example=mesh-grazing`.
2. The observations are noise-free synthetic Johnson V fluxes computed on an 8,000-triangle mesh at 512 unique phases. The live model starts at 1,000 triangles per star. Check the residuals even if the main eclipse dominates the plot.
3. Open **Possible grazing eclipse** beside Plot settings and choose **Use 8,000 triangles** in the panel below the plots. Agreement with these synthetic observations checks that PHOEBE used the requested resolution. It cannot establish convergence by itself.
4. Use **Compute settings → Native mesh** to compare 4,000, 8,000 and 16,000 at fixed stellar parameters and phase sampling. Look at the eclipse depth, contact phases and residuals. Resolve discrepancies before fitting.

## What changes

- The mesh selector sets PHOEBE's target number of triangles on each stellar surface. A contact binary has a shared envelope. The realized count can differ from the target. Explicit options are 1,000, 1,500, 4,000, 8,000 and 16,000. The preset follows Preview or Refined. Preview uses 400 for ordinary detached models, 600 for hot primaries or 800 for contact and semi-detached models. Refined requests 1,500.
- An explicit mesh overrides the preset for the current system, including every native fit trial and the final curve. It persists in saved sessions. New examples or imports start at preset resolution except for the mesh demo. Ou 5 retains its calibrated resolution. The separate orbit viewer has its own drawing mesh.
- The warning uses orbital geometry at both conjunctions, including eccentric phase offsets. It flags a projected separation of 0.95 to 1.045 times the sum of the radii or a crossing narrower than five intervals on the 512-interval grid. This detached-star approximation can miss features of distorted stars. It is disabled for contact and semi-detached models. It does not measure the observed depth or guarantee accuracy.
- The **Possible grazing eclipse** or **Narrow eclipse** button beside Plot settings opens the guidance panel below the plots without shifting their layout. Compare the completed curves and residuals before and after refinement with the same stellar and orbital sliders. If the dip still changes with resolution, don’t interpret small shifts as physics. The panel offers 8,000 triangles and, where appropriate, 513 native phases. Clicking it never lowers an existing finer setting. No resolution changes happen as the result of a warning alone. Phase sampling and mesh density affect different errors. Very brief events can still need a dedicated phase grid. Check the trial phase count separately when fitting. Large meshes can be particularly slow with irradiation.
- Parameter JSON records the selected override and, for a completed native model, the effective target. A cached native curve can only satisfy a request for the same mesh and compatible phase sampling.

## Which preview is shown

Direct is the default in all 21 native Lab model filters, including Johnson V. The original Classic comparison remains selectable where supported. For the grazing correction the light curve uses a fixed CK2004 intensity table and coefficients for the selected band. The browser checks each file's SHA-256 before inference. The local fit smoothly blends back into Direct outside the limiting conjunction. It is independent of the loaded photometry. The chart marks it with an amber label in the supported range. The original extrapolation and physical guards remain active.

The correction is limited to detached eccentric binaries with ordinary CK2004 atmospheres, within the bounds in `site/experiment/classic-multiband/grazing.mjs`. In particular the impact weight is maximal from 0.952 through 1.045, tapering to zero at 0.92 and 1.08. This is distinct from the warning, which can also flag a circular, hot or otherwise unsupported detached eclipse. Other geometries and atmospheres use their own base previews where available. An unconfirmed grazing fit, a missing model, invalid predicted flux or a two-blackbody preset requires native calculation. Invalid physical configurations may first require correcting stellar inputs.

Preview values never supply a fit, a final scientific curve, statistics or exported model flux. The plot's preview agreement describes the entire currently sampled curve. The separate mesh report measures the small dip with an error normalized by the light lost in that eclipse.

## Mesh validation

The [offline review](../site/mesh-review/index.html) and [one-row-per-filter CSV](../site/mesh-review/filter-choices.csv) give the 21 choices. All 21 passbands enable the frozen correction in the tested region. The new decision was SDSS u. Among its 26 originally small development dips, median dip-relative error changed from 1.010 at 1,000 triangles to 0.187 at 8,000. Ten of the 13 original failures met the paired evidence rule. Keeping the coarse score wherever evidence was insufficient gave a conservative median of 0.414. On 19 small events from 14 fresh binaries the fine-mesh median was 0.093 and the conservative median was 0.123.

These are aggregate results. Nine of the 334 fresh filter and eclipse comparisons had a dip-relative error of at least one on the finer mesh. They came from three settings of two irradiated Roche binaries. None met the attribution rule. Neither a smooth preview nor a particular triangle count establishes convergence.

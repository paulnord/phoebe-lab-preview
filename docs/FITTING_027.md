# Joint fitting in PHOEBE Lab 0.2.7

Use the Colab native runtime for the joint fit. The original single-light-curve workflow is still available.

- Load your first light curve and open **Fit selected parameters → Fit multiple light curves and radial velocities** to add more light curves and radial velocities. Use the same orbital phase convention, or the same day and time standard for all timestamped series. A phase-only file cannot constrain the epoch.
- Choose the observed passband of each photometric series. Each retains its own flux scale, exposure time and third-light fraction. Give the exposure in seconds, not the gap between measurements. Use zero where there is no correction to apply; do not guess the dilution just to improve the residuals.
- Enter velocities and errors in km/s, and distinguish the two stars. When combining velocities and light curves, supply either actual point errors or an explicit representative error for each series. Units and error weights matter: a large dataset is not automatically the more precise one.
- Begin by fitting a few parameters, not all of them. Set the primary temperature from spectroscopy or a published value when available. An opt-in temperature fit uses the temperature ratio for the second star; normalized flux in multiple bands still does not necessarily fix both absolute temperatures independently.
- Inspect residuals by dataset. Each light curve can have a different filter and normalization, but the trial shares one orbit and stellar geometry. For a narrow eclipse or long integration, compare the solution at a finer native phase grid before interpreting small changes.
- Reported uncertainty is a local diagnostic around the solution and is conditional on the selected model and error estimates. It is not a global search or a posterior distribution, and it does not account for uncertainty in a fixed dilution, passband, or exposure. A rank-deficient or bound-limited result is not a precise measurement.

With RV observations loaded, use **Systemic velocity (γ)** directly under **Radial velocities** to move both model velocity curves up or down. Enter a precise value in km/s beside the slider. This only changes the RV comparison, not either star’s amplitudes, the light curve, or the saved best-fit result. A completed joint fit sets the displayed offset to its fitted γ; it still estimates that value automatically. With no RV observations, the preview stays centered at zero.

Velocity predictions use the stars’ center-of-mass motion, not changes in line profiles during eclipses. Separate observing campaigns can require different radial-velocity zero points, changing orbital elements, additional light, or a temperature constraint. Treat a poor fit with these effects as a model limitation. Do not change the time standard, passband or units merely to obtain a lower score.

Open **Parameters** after a completed fit to see its local 1σ standard errors beside the fitted values. The copied TSV, parameter JSON, and printable report carry those errors as well. A fixed or derived value does not get a fabricated error bar. The automatically profiled systemic velocity is reported without a standard error. If you change a fitted model input or load different data, the updated snapshot does not retain uncertainties from the earlier fit.

Once the joint fit completes, use **Joint-fit datasets → Display dataset** above the plots to inspect its fitted light curves or either star’s velocities, with a separate residual plot. The chooser opens on the main workbench view and follows the same orbital phase display. Switching datasets here does not recompute the fit, change the sliders, or alter the main dataset used for fitting. The chooser disappears when the accepted result is no longer current.

For final plots, repeated datasets with the same effective stellar model and passband share one raw 513-phase calculation. Exposure averaging, dilution, normalization and residuals remain separate. There is no cross-passband cache or measured wall-time claim for this change.

## Try the built-in control

In the same fit dialog, choose **Load simulated joint-fit demo**. It loads Johnson V, Johnson B (120-second integrations), and both simulated velocity series. Reopen the fit dialog and run the selected epoch and mass-ratio fit. Open **Fit results** to inspect the separate model curves and residuals or save the diagnostic JSON. The values used to generate the control are q=0.933 and systemic velocity +23 km/s; the starting q is 0.91 and the epoch starts 0.008 d late.

An automated Chromium run using the real Colab launcher and a native PHOEBE 2.5.4 kernel finished the four-series fit, exported diagnostic JSON, and recovered q=0.933001, systemic velocity +23.000 km/s, and the input epoch within 8 seconds. This verifies wiring and a controlled calculation, not accuracy on measured stars. Tests do not imply that the hosted Colab service itself was exercised.

```sh
python -m pytest -q tests/test_joint_fit.py tests/test_colab_lab.py
```

## Measured validation: V570 Per

The offline source helper `tools/v570_tess_control.py` reconstructs the two TESS observations from NASA/MAST and the paired velocities from [Tomasella et al., Table 2](https://doi.org/10.1051/0004-6361:20079305). No observation rows are included in the repository. The TESS sectors are in the **same** filter and were phase-folded using their published BJD ephemeris; the RVs use their published HJD ephemeris. This is a joint fit, not a shared-epoch test across two time standards. The synthetic B/V example supplies the separate two-passband check.

The native 513-phase run used 1,586 S18 points, 2,417 S58 points, and 31 velocities per star. With geometry and temperatures fixed, it gave q=0.93017 and a common systemic velocity of +23.13 km/s; a separate fit to the RVs alone gives q=0.93123 and +23.12 km/s. The joint reduced chi-square was **78.3**, with TESS residual RMS 0.25% and 0.26% of normalized flux. The fixed model does not explain the photometry at its nominal precision, so this validates the joint calculation and its RV solution, not the stellar parameters or formal local error bars.

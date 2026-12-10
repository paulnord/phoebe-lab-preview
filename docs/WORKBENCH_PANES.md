# Workbench panes (v0.2.0 development)

At 1101 CSS pixels and above, model controls, graphs, and results scroll
independently. Drag the divider between controls and graphs, or focus it and
use Left/Right (Shift for a larger step); double-click to restore the default.
The graph header stays in place and links to Light curve, RV, and Residuals.
Use its **View stars & orbit** button to open the existing viewer, including
the Earth and overhead views and phase scrubber.

At narrower widths, use **Controls**, **Plots**, and **Results**. The tabs
change only the view: sliders, current curves, and results are not recreated
and no calculation is started. **View stars & orbit** remains available in
the tab bar. Print report includes the graphs and results even when you open
it from another tab.

Tests: `python tests/workbench_panes_browser.py` (Chromium, Playwright, and the
Colab HTTP probe), plus the existing Colab bridge, M 3-1, and print tests.

Surface physics stays under the model controls. Compute settings next to Fit
hold the final curve phase count and worker count; the trial phase count
remains in the Fit dialog.

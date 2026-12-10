# Examples picker (v0.2.0 development)

The Examples button opens grouped choices: Start here, Geometry demos,
Observed binaries, and Hot compact binaries (native Colab only). Expand
a target or data source to see its variants. Choosing a row does not change
the current dataset; select Load example when ready.

The original loader keys and deep links are retained. The three Kepler KIC
4544587 entries share one target. The G283.7 published V and calibrated local
starting settings remain distinct, even though they use the same observations.
Hot-star rows distinguish observations-only filters and Johnson V proxies.
Synthetic hot-star controls are kept as regression fixtures and can still be
opened from existing direct links, but are not listed in the picker. The
optional G283.7 preview preset still requires matching passband fingerprints.

Browser integration: `python tests/grouped_examples_browser.py`.

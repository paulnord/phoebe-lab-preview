# On-demand hot-atmosphere tables (v0.2.0 development)

The development Colab uses PHOEBE 2.5.4 and requests the official CK2004 and
blackbody subset of Johnson V and Bolometric:900-40000 at startup. It requests
the full pair only when a native TMAP sdO forward model needs it. Successful
downloads are reused in the current runtime; ordinary and blackbody models
continue to use the compact pair. A failed TMAP download does not change the
ordinary registry or silently substitute a blackbody model.

The sampled official pair was 63.1 MiB compact versus 164.7 MiB full. Every
compact data extension and all physical passband metadata were compared
against the corresponding full training file. The blackbody preview accepts
this known compact pair by checked SHA-256 equivalence; unknown table
revisions do not inherit calibrated previews. TMAP preview calibration still
requires exact hashes of the full pair. Filter proxy labels are unchanged.

The opt-in launcher changes neither the public notebook pin nor other uses
of `NativeKernel`. Replay with `tests/lazy_hot_passbands_native.py` against the
official compact and full FITS fixtures and PHOEBE 2.5.4.

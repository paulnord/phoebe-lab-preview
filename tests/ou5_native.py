"""Test the WFC examples in the native PHOEBE 2.5.4 kernel."""

import importlib.util
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("launcher", ROOT / "notebooks/phoebe_lab_colab.py")
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


def main():
    kernel = launcher.NativeKernel(ROOT / "site")
    engine = kernel.model
    try:
        for tag, count in zip("gri", (64, 67, 93)):
            obs = json.loads((ROOT / f"site/examples/ou5-int-wfc-{tag}.json").read_text())
            band = f"INTWFC:{tag}"
            params = obs["starting_parameters"]
            p = engine.parameters(params)
            engine._check_native_passband(obs, p)
            record = engine._ou5().MANIFEST[band]
            result = engine.compute(dict(dataset=obs, parameters=params))
            assert result["source"] == "ou5_reference" and result["passband"] == band
            assert result["passband_sha256"] == record["table_sha256"]
            comp = result["comparison"]
            assert len(comp["phase"]) == count and np.all(np.diff(comp["phase"]) >= 0)
            assert abs(comp["weighted_rms_mag"] - record["weighted_rms_mag"]) < 1.0e-7
            times = dict(zip(obs["source_indices"], obs["exposure_seconds"], strict=True))
            assert [times[i] for i in comp["source_indices"]] == comp["exposure_seconds"]
            for data, mode in [
                (dict(obs, exposure_seconds=obs["exposure_seconds"][:-1]), params),
                (dict(obs, native_passband="INTWFC:i" if tag != "i" else "INTWFC:g"), params),
                (dict(obs, atlas_id="other"), dict(params, model_passband="INTWFC:g")),
            ]:
                try:
                    engine.compute(dict(dataset=data, parameters=mode))
                except ValueError:
                    continue
                raise AssertionError("accepted mismatched WFC data")
            _, grid, flux, _ = engine._ou5().reference(band)
            indices = np.linspace(0, len(grid) - 1, 13, dtype=int)
            registry = engine._ou5().passbands._pbtable
            original = registry["Bolometric:900-40000"]
            _, fresh = engine._ou5().native_flux(
                engine._hot_primary_flux, p, "refined", grid[indices], 6000
            )
            assert registry["Bolometric:900-40000"] is original
            err = np.abs(fresh / flux[indices] - 1).max()
            print(band, "maximum fractional discrepancy", err, flush=True)
            np.testing.assert_allclose(fresh, flux[indices], rtol=1.0e-9, atol=0.0)
        # Switch between restricted and full tables in both directions in a warm kernel.
        for _ in range(2):
            assert engine._ensure_matched_band("INTWFC:i") == engine.EXTRA_SHA256["INTWFC:i"]
            assert engine._ensure_matched_band("INTWFC:i", True) == record["table_sha256"]
        for target in ("2MASS:J", "INTWFC:g", "SDSS:i", "INTWFC:i"):
            controls = engine.parameters(dict(params, model_passband=target))
            engine._check_native_passband(obs, controls)
            assert controls["_ou5"] and controls["_matched_passband"] == target
            _, values = engine._ou5().native_flux(
                engine._hot_primary_flux, controls, "preview", np.arange(13)/13-.5, 600
            )
            assert np.isfinite(values).all() and min(values) > 0
            bundle = engine._hot_bundles[("tmap_sdO", target, None, True)]
            expected = "energy" if target.startswith("2MASS:") else "photon"
            assert bundle.get_value("intens_weighting@observed_lc") == expected
        edited = engine.compute(dict(dataset=obs, parameters=dict(params, inclination=82.0)))
        assert edited["source"] == "ou5_live" and edited["integration_nodes"] == 5
        assert len(edited["comparison"]["model_at_data"]) == count
        assert np.isfinite(edited["comparison"]["weighted_rms_mag"])
        print("Passed native Ou 5 checks.")
    finally:
        kernel.close()


if __name__ == "__main__":
    main()

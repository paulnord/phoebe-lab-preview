"""Exercise exact PHOEBE 2.5.4 with the staged dev tables or the live passband service."""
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
    bands = json.loads((ROOT / "site/experiment/classic-multiband/manifest.json").read_text())["bands"]
    assert tuple(bands) == kernel.model.MODEL_BANDS
    extra = ("Cousins:R", "SDSS:u", "SDSS:i", "SDSS:z", "2MASS:J", "2MASS:H", "2MASS:Ks", "INTWFC:i")
    assert tuple(bands[13:]) == extra
    examples = json.loads((ROOT / "site/examples/filter-comparison.json").read_text())
    assert set(examples["curves"]) == set(kernel.model.MODEL_BANDS)

    def run(band, dataset, p, **extra):
        payload = dict(parameters=dict(p, model_passband=band, **extra), dataset=dataset, plot_phases=129, workers=1)
        result = kernel.run("test", "compute", payload)["result"]
        assert result["native_python"] and result["passband"] == band
        assert len(result["model"]) == 129 and np.all(np.isfinite(result["model"]))
        if band != "Johnson:V":
            assert len(result["passband_sha256"]) == 64 and result.get("source") != "stored_exact"
        print(dataset["name"], band, result.get("hot_atmosphere", ""), flush=True)
        return np.array(result["model"])

    try:
        data = json.loads((ROOT / "site/example.json").read_text())
        curves = [run(band, data, {}) for band in kernel.model.MODEL_BANDS]
        for band, model in zip(extra, curves[-len(extra):]):
            assert kernel.model._ensure_matched_band(band) == examples["curves"][band]["table_sha256"]
            assert sum(np.max(np.abs(model - other)) < 1e-6 for other in curves)==1
        assert all(np.max(np.abs(curve - curves[0])) > 1e-5 for curve in curves[1:])
        np.testing.assert_allclose(run("Johnson:V", data, {}), curves[0], atol=1e-10)
        run("SDSS:g", data, {}, distortion=True)
        try:
            kernel.run("mismatch", "fit", dict(dataset=data, parameters={"model_passband":"Johnson:B"},
                                               fit=["inclination"], workers=1))
        except ValueError as error:
            assert "observed passband" in str(error)
        else:
            raise AssertionError("Fit accepted a different filter from the synthetic observations")
        for slug, band in [("demo-contact", "TESS:T"), ("demo-semi-primary", "Johnson:B"),
                           ("demo-semi-secondary", "Cousins:I"), ("observed-g2837", "GaiaDR3:BP"),
                           ("observed-m31", "GaiaDR3:RP"), ("demo-contact", "Cousins:R"),
                           ("demo-semi-primary", "SDSS:u"), ("demo-semi-secondary", "SDSS:i"),
                           ("observed-g2837", "SDSS:z")]:
            data = json.loads((ROOT / f"site/examples/{slug}.json").read_text())
            run(band, data, data["starting_parameters"])
            if slug == "observed-g2837" and band == "SDSS:z":
                run("SDSS:u", data, data["starting_parameters"], hot_atmosphere="blackbody")
            elif slug == "observed-g2837":
                run("SDSS:g", data, data["starting_parameters"], hot_atmosphere="blackbody")
    finally:
        kernel.close()


if __name__ == "__main__":
    main()

"""Run with PHOEBE 2.5.4, standard bolometric/V tables, and network or local small tables."""
import importlib.util
import json
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("phoebe_lab_colab", ROOT / "notebooks/phoebe_lab_colab.py")
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)

def main():
    k = launcher.NativeKernel(ROOT / "site")
    try:
        for slug, band in [("th315-ogle-i", "OGLE-IV:I"), ("phr1040-gaia-g", "GaiaDR3:G")]:
            dataset = json.loads((ROOT / "site/examples" / f"observed-{slug}.json").read_text())
            payload = {"dataset": dataset, "parameters": dataset["starting_parameters"],
                       "plot_phases": 129, "workers": 1}
            start = k.run(slug, "compute", payload)["result"]
            params = dict(payload["parameters"], inclination=payload["parameters"]["inclination"] - 1)
            changed = k.run(slug + "-changed", "compute", dict(payload, parameters=params))["result"]
            for result in (start, changed):
                assert result["passband"] == band and len(result["passband_sha256"]) == 64
                assert result["hot_atmosphere"] == "blackbody" and "fit" not in result
                assert len(result["model"]) == 129 and np.all(np.isfinite(result["model"]))
                assert len(result["comparison"]["flux"]) == len(dataset["x"])
            assert max(abs(np.array(start["model"]) - changed["model"])) > .001
            for bad in (dict(payload, parameters=dict(params, hot_atmosphere="tmap_sdO")),
                        dict(payload, dataset=dict(dataset, native_passband="Johnson:V"))):
                try: k.run("bad", "compute", bad)
                except ValueError: pass
                else: raise AssertionError("Unsupported band/atmosphere did not fail closed")
            if slug in ("phr1040-gaia-g", "th315-ogle-i"):
                v = k.run(slug + "-v-model", "compute", dict(payload, parameters=dict(
                    payload["parameters"], model_passband="Johnson:V")))["result"]
                assert v["passband"] == "Johnson:V" and np.all(np.isfinite(v["model"]))
                assert max(abs(np.array(start["model"]) - v["model"])) > 1e-6
                restored = k.run(slug + "-matched-model", "compute", dict(payload, parameters=dict(
                    payload["parameters"], model_passband=band)))["result"]
                assert restored["passband"] == band
                assert v["secondary_atmosphere"] == start["secondary_atmosphere"] == "blackbody"
                assert v["secondary_gravb_bol"] == restored["secondary_gravb_bol"] == start["secondary_gravb_bol"]
                np.testing.assert_allclose(restored["model"], start["model"], rtol=1e-9)
            print(slug, band, "two native curves", start["passband_sha256"], flush=True)
    finally:
        k.close()

if __name__ == "__main__":
    main()

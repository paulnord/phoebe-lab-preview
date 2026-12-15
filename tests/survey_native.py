"""Exercise the original presets, corpus atmospheres and finite Kepler cadence in native PHOEBE."""
from pathlib import Path
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "notebooks"))
import phoebe_lab_colab as launcher


def check():
    kernel = launcher.NativeKernel(ROOT / "site")
    engine = kernel.model

    def load(slug):
        return json.loads((ROOT / "site/examples" / (slug + ".json")).read_text())

    def run(data, **settings):
        p = {**data.get("starting_parameters", {}), **settings}
        payload = dict(dataset=data, parameters=p, workers=1, plot_phases=129)
        r = kernel.run("survey", "compute", payload)["result"]
        band = settings.get("model_passband") or data.get("observed_passband") or data.get("native_passband")
        assert r["passband"] == band
        if band in engine.SURVEY_SHA256:
            assert engine.SURVEY_SHA256[band] == r["passband_sha256"]
        assert np.isfinite(r["model"]).all() and min(r["model"]) > 0
        return r

    try:
        for b in engine.SURVEY_SHA256:
            assert engine._ensure_matched_band(b) == engine.SURVEY_SHA256[b]
        # Cross-check arbitrary cadence centers against independent midpoint quadrature.
        x = np.array([-.5, -.26, -.1, 0., .085, .32, .43, .5])
        y = np.array([.5, 1., .9, .75, .9, 1., .62, .5])
        at = np.array([-.5, -.48, 0., .27, .48, .5])
        expected = np.interp((at[:, None]+np.linspace(-.05, .05, 20001)+.5)%1-.5,x,y)
        integrated = engine._cadence_average(x,y,at,{"integration_seconds":8640},{"period":1})
        np.testing.assert_allclose(integrated, np.trapezoid(expected,axis=1)/20000,atol=1e-9)
        for suffix in ("","-time"):
            data=load("kepler-4544587"+suffix)
            assert data["observed_passband"]=="Kepler:mean" and data["integration_seconds"]==1765.5
            averaged=run(data)
            raw=run(dict(data,integration_seconds=0))
            assert averaged["integration_seconds"]==1765.5
            p=data["starting_parameters"]
            f=np.asarray(raw["model"])/raw["comparison"]["normalization"]
            for query, target in ((averaged["phases"],averaged["model"]),
                                  (averaged["comparison"]["phase"],averaged["comparison"]["model_at_data"])):
                q=np.asarray(query)
                integrated = engine._cadence_average(np.asarray(raw["phases"]), f, q, data, p)
                np.testing.assert_allclose(integrated * averaged["comparison"]["normalization"],target,atol=1e-11)
            assert np.max(abs(np.asarray(raw["model"])-averaged["model"]))>1e-4
            print(data["name"],"cadence and native comparisons passed")
        for slug in ("th315-ogle-i","phr1040-gaia-g"):
            data=load("observed-"+slug)
            original=run(data)
            assert original["secondary_atmosphere"]=="blackbody"
            try:
                alt=run(data,companion_atmosphere="ck2004")
            except ValueError as exc:
                assert slug=="th315-ogle-i" and "atmosphere extrapolation" in str(exc),exc
            else:
                assert slug=="phr1040-gaia-g" and alt["secondary_atmosphere"]=="ck2004"
            np.testing.assert_allclose(run(data)["model"],original["model"],atol=1e-10)
            print(slug,"companion settings and original native calculation verified")
        for segment in ("11a","11b"):
            data=load("observed-th315-k2-"+segment)
            try:
                run(data,model_passband="Kepler:mean")
            except ValueError as exc:
                assert "observations only" in str(exc)
            else:
                raise AssertionError("K2 ran as a modeled example")
    finally:
        kernel.close()


if __name__=="__main__":
    check()

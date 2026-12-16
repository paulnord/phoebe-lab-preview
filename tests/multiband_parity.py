"""Compare browser predictions with all 360 independent systems from a staged review checkout.

Use the original experiment's stage.py test first. Pass the path to classic_multiband or survey3
and the resulting MB_WORK/full/test directory as the two command-line arguments.
"""
import json
import os
from pathlib import Path
import sys

import numpy as np
from playwright.sync_api import sync_playwright
from colab_ui_bridge_browser import ROOT, launcher, ProbeKernel

experiment = Path(sys.argv[1]).resolve()
staged = Path(sys.argv[2]).resolve()
sys.path.insert(0, str(experiment))
from common import GROUPS, bands, model_name, systems
from regress import prediction

MODELS = ROOT / "site/experiment/classic-multiband"

# Append the same asset readiness check as the pinned experiment. No observed light
# curve, previous native result, or preview trained on this test set enters the page.
source = (ROOT / "site/assets/app.js").read_text().split("const nativeFiles=bindNativeFiles(")[0]
source += (experiment / "classic-harness.js").read_text().split("globalThis.classicBatch =")[0]
source += """
const runtime = await import('../experiment/classic-multiband/load.mjs').then(m => m.openRuntime());
const mb = await import('../experiment/classic-multiband/predict.mjs');
globalThis.batch = async ({group,band,method,rows}) => {
  const spec = await runtime.load(group,band,method);
  return rows.map(p=>{
    const result=mb.predict(spec,p,controls=>classicView(controls,syntheticV,true));
    if (!result) return null;
    if (result.phases.length!==513 || result.model[0]!==result.model[512] ||
        result.phases.some((v,i)=>v!==i/512-.5)) throw Error('Incorrect grid or endpoint');
    return result.model.slice(0,512);
  });
};
"""


def check(page):
    lookup = {row["id"]: row["p"] for row in systems(staged.name)}
    worst = 0
    counts = dict(corrected=0, direct=0)
    for group in GROUPS:
        with np.load(staged / (group + ".npz")) as data:
            x, prior, classic = data["x"], data["prior"], data["classic"]
            rows = [lookup[key] for key in data["ids"]]
        for band in (bands()[1:] if experiment.name=="survey3" else bands()):
            with np.load(MODELS / model_name(group, band)) as model:
                for method in (["direct", "corrected"] if band != "Johnson:V" else ["direct"]):
                    current, features = model, x
                    if method == "direct" and "direct_scale" in model:
                        scale = model["direct_scale"]
                        current = dict(model, centers=model["centers"] * scale)
                        features = x * scale
                    expected = prediction(current, features, prior, classic, method)
                    if method=="direct" and group in ("blackbody", "tmap_sdO"):
                        from survey_heating_reference import heated_prediction
                        expected = heated_prediction(group, band, rows, x, prior, expected, bands().index(band))
                    actual = page.evaluate("payload => batch(payload)", dict(
                        group=group, band=band, method=method, rows=rows))
                    for i, (out, truth) in enumerate(zip(actual, expected, strict=True)):
                        ok = np.all(np.isfinite(truth) & (truth > 0))
                        assert (out is not None) == ok, (group, band, method, i, ok)
                        if ok:
                            error = np.max(np.abs(truth - out))
                            assert error < 1e-8, (group, band, method, i, error)
                            worst = max(error, worst)
                            counts[method] += 1
        print(group, counts, "maximum absolute difference", worst, flush=True)


if __name__ == "__main__":
    hashes = json.loads((ROOT / "site/experiment/hot-wide/validation.json").read_text())["table_sha256"]
    os.environ["PHOEBE_HOT_PASSBAND_METADATA"] = json.dumps({k: {"sha256": v} for k, v in hashes.items()})
    server = launcher.start_lab(ROOT / "site", kernel=ProbeKernel(), joint_hot=True)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"), args=["--no-sandbox"])
            page = browser.new_page()
            page.on("pageerror", lambda err: print(err, flush=True))
            page.route("**/assets/app.js*", lambda r: r.fulfill(body=source, content_type="text/javascript"))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.wait_for_function("!!globalThis.batch && globalThis.classicReady?.()")
            check(page)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

"""Fail closed for missing previews, wrong native bands and wrong exposure windows."""
import json
import os
from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ROOT, launcher
from grouped_examples_browser import CatalogProbe, CALIBRATION
from examples_picker_helpers import load_example


class RefusalProbe(CatalogProbe):
    def __init__(self):
        super().__init__()
        self.fail = None

    def result(self,payload,fit=False):
        result = super().result(payload,fit)
        if self.fail == "filter":
            result["passband"] = "Johnson:V"
        if self.fail == "cadence":
            result.pop("integration_seconds",None)
        return result


def check():
    os.environ["PHOEBE_HOT_PASSBAND_METADATA"] = json.dumps({k:{"sha256":v} for k,v in CALIBRATION.items()})
    kernel=RefusalProbe()
    server=launcher.start_lab(ROOT/"site",kernel=kernel,joint_hot=True)
    errors=[]
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"),args=["--no-sandbox"])
            page=browser.new_page(viewport={"width":1450,"height":1000})
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            export=page.locator("#export-button")
            band=page.locator("#model-passband")
            method=page.locator("#multiband-method")
            companion=page.locator("#companion-atmosphere")
            message=page.locator("#model-status-text")
            comparison=page.locator("#passband-comparison")
            fit=page.locator("#fit-button")
            expect(export).to_be_enabled(timeout=20000)
            page.locator("#effects summary").click()
            kernel.fail="filter"
            band.select_option("OGLE-IV:I")
            expect(message).to_contain_text("wrong passband",timeout=15000)
            expect(page.locator("#passband-help")).to_contain_text("unavailable")
            expect(export).to_be_disabled()
            expect(fit).to_be_disabled()
            kernel.fail="cadence"
            load_example(page,"examples/kepler-4544587-time.json")
            expect(band).to_have_value("Kepler:mean")
            expect(message).to_contain_text("wrong observation cadence",timeout=15000)
            expect(export).to_be_disabled()
            kernel.fail=None
            for filename in ("examples/kepler-4544587.json","examples/kepler-4544587-time.json","kepler-tuned"):
                load_example(page,filename)
                expect(band).to_have_value("Kepler:mean")
                expect(export).to_be_enabled(timeout=15000)
                expect(fit).to_be_enabled()
                expect(comparison).to_contain_text("Observed: Kepler · Model: Kepler / K2 · 29.4 min average")
                assert kernel.inputs[-1]["dataset"]["integration_seconds"]==1765.5
                with page.expect_download() as download:
                    export.click()
                rows=download.value.path().read_text().splitlines()
                assert rows[0].endswith(",passband,integration_seconds")
                assert all(r.endswith(",Kepler:mean,1765.5") for r in rows[1:])
                method.select_option("direct")
                expect(page.locator("#preview-agreement")).to_contain_text("Direct vs PHOEBE",timeout=15000)
            load_example(page,"examples/observed-phr1040-gaia-g.json")
            expect(band).to_have_value("GaiaDR3:G")
            expect(export).to_be_enabled()
            expect(companion).to_have_value("blackbody")
            expect(method).to_be_hidden()
            original=dict(kernel.inputs[-1]["parameters"])
            companion.select_option("ck2004")
            expect(export).to_be_enabled()
            assert kernel.inputs[-1]["parameters"]==dict(original,companion_atmosphere="ck2004")
            expect(method).to_be_visible()
            method.select_option("direct")
            expect(page.locator("#preview-agreement")).to_contain_text("Direct vs PHOEBE",timeout=15000)
            band.select_option("Kepler:mean")
            expect(export).to_be_enabled()
            assert kernel.inputs[-1]["parameters"]==dict(original,companion_atmosphere="ck2004",model_passband="Kepler:mean")
            expect(comparison).to_contain_text("Observed: Gaia DR3 G")
            expect(comparison).to_contain_text("different filter")
            expect(fit).to_be_disabled()
            companion.select_option("blackbody")
            expect(export).to_be_enabled()
            expect(method).to_be_hidden()
            # An unavailable model file must never affect a successful native curve.
            page.route("**/detached--GaiaDR3_G.npz*",lambda route: route.abort())
            load_example(page,"example.json")
            expect(band).to_have_value("Johnson:V")
            band.select_option("GaiaDR3:G")
            expect(export).to_be_enabled()
            method.select_option("direct")
            expect(page.locator("#preview-agreement")).to_contain_text("Preview files unavailable",timeout=12000)
            expect(export).to_be_enabled()
            assert not errors,errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print("Wrong filter and cadence refused, KIC cadence CSV, companion switch and missing file labels verified.")


if __name__=="__main__":
    check()

"""Test the candidate through the same browser + native bridge used by Colab."""
import importlib.util
import json
import os
from pathlib import Path
import sys
from playwright.sync_api import expect, sync_playwright

root=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("phoebe027_launcher",root/"notebooks"/"phoebe_lab_colab.py")
launcher=importlib.util.module_from_spec(spec);spec.loader.exec_module(launcher)
server=launcher.start_lab(site=root/"site",joint_hot=True)
base=f"http://127.0.0.1:{server.server_address[1]}"
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"),args=["--no-sandbox","--disable-dev-shm-usage"])
        page=browser.new_page(viewport={"width":1280,"height":900},accept_downloads=True)
        page.add_init_script("window.Worker=class {constructor(){throw Error('WebAssembly fallback forbidden in this test')}};")
        errors=[];page.on("pageerror",lambda error:errors.append(str(error)))
        page.goto(base+"/",timeout=25000)
        fit=page.locator("#fit-button");expect(fit).to_be_enabled(timeout=90000)
        fit.click()
        page.locator("#joint-inputs summary").click()
        preset=page.locator("#joint-native-preset");expect(preset).to_be_visible();preset.click()
        expect(page.locator("#fit-dialog")).to_be_hidden()
        expect(page.locator("#dataset-name")).to_contain_text("Simulated binary")
        expect(fit).to_be_enabled(timeout=90000)
        fit.click()
        expect(page.locator("#joint-fit-epoch")).to_be_checked()
        expect(page.locator("#joint-fit-teff")).to_be_enabled()
        expect(page.locator("#joint-fit-mass")).to_be_enabled()
        page.locator("#fit-form button[type=submit]").click()
        result=page.locator("#fit-result-button");expect(result).to_be_visible(timeout=150000);result.click()
        panel=page.locator("#fit-result-dialog");expect(panel).to_be_visible()
        expect(panel).to_contain_text("Johnson B")
        expect(panel).to_contain_text("Johnson V")
        expect(panel).to_contain_text("systemic velocity")
        with page.expect_download() as event:
            page.locator("#fit-result-export").click()
        report=json.loads(event.value.path().read_text())
        assert report["fit"]["joint"] and report["fit"]["uncertainty"]["status"]=="available",report["fit"]
        assert abs(report["parameters"]["epoch"]-2451895.2371)<.0015 and abs(report["parameters"]["mass_ratio"]-.933)<.008
        assert len(report["photometry"])==len(report["radial_velocity"])==2
        assert not errors,errors
        print(json.dumps({"ok":True,"q":report["parameters"]["mass_ratio"],"epoch":report["parameters"]["epoch"],
                          "gamma":report["fit"]["systemic_velocity_kms"],"datasets":len(report["photometry"])+len(report["radial_velocity"])}))
finally:
    launcher.stop_lab()

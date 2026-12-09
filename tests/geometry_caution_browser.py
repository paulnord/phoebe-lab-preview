"""Verify physical rejection and recovery through the Colab workbench transport."""
import os
import json
from pathlib import Path


from playwright.sync_api import expect, sync_playwright

from colab_ui_bridge_browser import ProbeKernel, launcher

kernel = ProbeKernel()
server = launcher.start_lab(Path(__file__).resolve().parents[1] / "site", kernel=kernel)
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(
            executable_path=os.environ.get("PHOEBE_CHROMIUM"),
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        page = browser.new_page()
        page.add_init_script("window.Worker=class {constructor(){throw Error('Unexpected browser PHOEBE worker')}};")
        page.goto(f"http://127.0.0.1:{server.server_address[1]}/?example=kepler-tuned")
        notice = page.locator("#geometry-caution")
        chart_legend = page.locator(".chart-legend")
        export = page.locator("#export-button")

        def change(key, value):
            page.locator("#number-" + key).evaluate(
                "(el,value)=>{el.value=value;el.dispatchEvent(new Event('change'));}", value
            )

        expect(export).to_be_enabled(timeout=15000)
        expect(notice).to_be_hidden()
        count = sum(call[:1] != ("cancel",) and call[1] == "compute" for call in kernel.calls)
        change("radius_primary", ".32")
        expect(notice).to_be_visible()
        expect(notice).to_contain_text("The detached model reaches a Roche limit")
        expect(notice).to_contain_text("primary 110.9%")
        expect(notice).to_contain_text("Reduce Primary radius or lower Eccentricity")
        expect(chart_legend).to_contain_text("Roche lobe")
        expect(export).to_be_disabled()
        expect(page.locator("#previous-curve-key")).to_be_hidden()
        expect(page.locator("#residual-summary")).to_have_text("—")
        expect(page.locator("#model-status-text")).to_contain_text("No model")
        assert sum(call[:1] != ("cancel",) and call[1] == "compute" for call in kernel.calls) == count

        change("radius_secondary", ".28")
        change("eccentricity", ".50")
        expect(notice).to_contain_text("The stars would overlap at closest approach")
        expect(notice).to_contain_text("120.0%")

        page.set_viewport_size({"width": 390, "height": 844})
        box = notice.bounding_box()
        assert box and box["width"] < 390
        assert notice.evaluate("(el)=>el.scrollWidth<=el.clientWidth")

        change("radius_primary", ".168")
        change("radius_secondary", ".146")
        change("eccentricity", ".268")
        expect(notice).to_be_hidden()
        expect(export).to_be_enabled(timeout=15000)

        page.goto(f"http://127.0.0.1:{server.server_port}/?example=sz-her")
        expect(page.locator("#dataset-name")).to_contain_text("SZ Herculis")
        expect(export).to_be_enabled(timeout=15000)
        slider=page.locator("#range-radius_primary")
        expect(slider).to_have_attribute("max","0.5")
        slider.dispatch_event("pointerdown")
        slider.evaluate("(el)=>{el.value=.40;el.dispatchEvent(new Event('input',{bubbles:true}));}")
        expect(chart_legend).to_contain_text("tested Johnson V radius preview")
        expect(export).to_be_disabled()
        slider.dispatch_event("pointerup")
        expect(export).to_be_enabled(timeout=15000)
        with page.expect_download() as download:
            page.locator("#save-button").click()
        session=json.loads(Path(download.value.path()).read_text())
        assert "radius_preview" not in session
        spec=json.loads((Path(__file__).resolve().parents[1]/"site/experiment/semi-radius.json").read_text())
        session["radius_preview"]=dict(spec,tracks=[spec["tracks"][0]])
        page.locator("#import-button").click()
        page.locator("#data-file").set_input_files(dict(name="session.json",mimeType="application/json",
                                                        buffer=json.dumps(session).encode()))
        expect(page.locator("#import-dialog")).not_to_be_visible()
        slider.dispatch_event("pointerdown")
        slider.evaluate("(el)=>{el.value=.405;el.dispatchEvent(new Event('input',{bubbles:true}));}")
        expect(chart_legend).to_contain_text("session Johnson V radius preview")
        slider.dispatch_event("pointerup")
        expect(export).to_be_enabled(timeout=15000)
        with page.expect_download() as download:
            page.locator("#save-button").click()
        assert json.loads(Path(download.value.path()).read_text())["radius_preview"]==session["radius_preview"]
        change("mass_ratio", ".49")
        change("radius_primary", ".50")
        expect(notice).to_contain_text("R/a = 0.4438")
        expect(export).to_be_disabled()
        expect(page.locator("#fit-button")).to_be_disabled()
        computes=sum(call[1]=="compute" for call in kernel.calls)
        change("mass_ratio", ".20")
        expect(notice).to_be_hidden()
        expect(export).to_be_enabled(timeout=15000)
        assert sum(call[1]=="compute" for call in kernel.calls)>computes
        expect(page.locator("#number-radius_primary")).to_have_value("0.500")
        page.locator("#donor").select_option("primary")
        expect(page.locator("#range-radius_secondary")).to_have_attribute("max","0.5")
        change("mass_ratio","1.5")
        change("radius_secondary",".39")
        expect(notice).to_be_hidden()
        expect(export).to_be_enabled(timeout=15000)
        change("radius_secondary",".50")
        expect(notice).to_contain_text("secondary")
        expect(export).to_be_disabled()
        browser.close()
        print("Geometry notes, mobile layout, both donor limits, radius interpolation and native recovery passed.")
finally:
    server.shutdown()

"""Verify the KIC local preview and release to the native Colab transport."""
import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from colab_ui_bridge_browser import launcher, ProbeKernel


class Recorder(ProbeKernel):
    def __init__(self):
        super().__init__()
        self.requested=[]
    def stream(self, job_id, operation, payload):
        if operation=="compute":
            self.requested.append(payload["parameters"])
            time.sleep(.75) # Leave time to observe the preview before completion.
        yield from super().stream(job_id, operation, payload)


kernel=Recorder()
root=Path(__file__).resolve().parents[1]
server=launcher.start_lab(root/"site", kernel=kernel)
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"),
                                   args=["--no-sandbox", "--disable-dev-shm-usage"])
        page=browser.new_page()
        page.add_init_script("window.Worker=class {constructor(){throw Error('Unexpected browser PHOEBE worker')}};")
        page.goto(f"http://127.0.0.1:{server.server_address[1]}/?example=kepler-4544587-time")
        expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
        expect(page.locator("#number-period")).to_have_value("2.1890973")
        page.locator("#example-choice").select_option("kepler-tuned")
        page.locator("#example-button").click()
        expect(page.locator("#dataset-name")).to_contain_text("tuned, unfolded")
        page.locator("#effects summary").click()
        expect(page.locator("#distortion")).to_be_checked()
        expect(page.locator("#irradiation")).to_be_checked()
        expect(page.locator(".chart-legend")).to_contain_text("KIC 4544587 · tides and heating")
        expect(page.locator("#export-button")).to_be_disabled()
        expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
        slider=page.locator("#range-inclination")
        slider.dispatch_event("pointerdown")
        slider.evaluate("el=>{el.value=87.4;el.dispatchEvent(new Event('input'));}")
        expect(page.locator(".chart-legend")).to_contain_text("KIC 4544587 · tides and heating")
        expect(page.locator("#export-button")).to_be_disabled()
        slider.dispatch_event("pointerup")
        expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
        p=kernel.requested[-1]
        assert p["distortion"] and p["irradiation"] and abs(p["inclination"]-87.4)<1e-8 and p["primary_mass"]==1.89,p
        assert p["epoch"]==54954.135787,p
        page.evaluate("""()=>{
          const stroke=CanvasRenderingContext2D.prototype.stroke;
          CanvasRenderingContext2D.prototype.stroke=function(...args){
            if(this.canvas.id==='light-curve' && this.strokeStyle==='#c43d3d')
                window.redStroke={dash:this.getLineDash(),filter:this.filter,alpha:this.globalAlpha};
            return stroke.apply(this,args);
          };
        }""")
        slider.dispatch_event("pointerdown")
        slider.evaluate("el=>{el.value=72;el.dispatchEvent(new Event('input'));}")
        expect(page.locator(".chart-legend")).to_contain_text("Red · rough KIC preview")
        red=page.evaluate("window.redStroke")
        assert red["dash"] == [] and red["filter"].startswith("blur(") and red["alpha"] < .5,red
        expect(page.locator("#export-button")).to_be_disabled()
        expect(page.locator("#rms-stat")).to_have_text("—")
        slider.dispatch_event("pointerup")
        expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
        assert kernel.requested[-1]["inclination"]==72
        assert kernel.requested[-1]["distortion"] and kernel.requested[-1]["irradiation"]
        page.locator('#number-radius_primary').evaluate("el=>{el.value=.32;el.dispatchEvent(new Event('change'));}")
        expect(page.locator(".chart-legend")).to_contain_text("Roche lobe")
        expect(page.locator("#export-button")).to_be_disabled()
        print("KIC Colab workbench: tested and fuzzy red previews, native release, exact-only export, and Roche gate passed.")
        browser.close()
finally:
    server.shutdown()
    server.server_close()

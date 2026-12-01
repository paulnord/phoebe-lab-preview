"""Exercise absolute temperature through the Colab UI and the native transport."""
import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from colab_ui_bridge_browser import launcher, ProbeKernel


class Recorder(ProbeKernel):
    def __init__(self):
        super().__init__()
        self.requests=[]
    def stream(self,job_id,operation,payload):
        self.requests.append(payload["parameters"])
        time.sleep(.45)
        yield from super().stream(job_id,operation,payload)


kernel=Recorder()
root=Path(__file__).resolve().parents[1]
server=launcher.start_lab(root/"site", kernel=kernel)
try:
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"),
                                   args=["--no-sandbox", "--disable-dev-shm-usage"])
        page=browser.new_page()
        page.add_init_script("window.Worker=class {constructor(){throw Error('Unexpected browser PHOEBE worker')}};")
        page.goto(f"http://127.0.0.1:{server.server_address[1]}/")
        def ready():
            expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
        def temp(t,label):
            slider=page.locator("#range-primary_teff")
            slider.dispatch_event("pointerdown")
            slider.evaluate("(el,t)=>{el.value=t;el.dispatchEvent(new Event('input'));}",t)
            expect(page.locator(".chart-legend")).to_contain_text(label)
            expect(page.locator("#export-button")).to_be_disabled()
            slider.dispatch_event("pointerup")
            ready()
            assert kernel.requests[-1]["primary_teff"]==t
        ready()
        temp(14000,"Native temperature grid · Original detached")
        page.locator('#number-mass_ratio').evaluate("el=>{el.value=.8;el.dispatchEvent(new Event('change'));}")
        ready()
        assert kernel.requests[-1]["mass_ratio"]==.8
        temp(10600,"Red · rough temperature preview from the last exact curve")
        for key,name in [("examples/observed-v2612-oph.json","V2612 Oph"),
                         ("observed-sz-her","SZ Her"),("kepler-tuned","KIC 4544587 (tuned)")]:
            page.locator("#example-choice").select_option(key)
            page.locator("#example-button").click()
            expect(page.locator("#dataset-name")).to_contain_text({"V2612 Oph":"V2612 Oph","SZ Her":"SZ Herculis","KIC 4544587 (tuned)":"tuned, unfolded"}[name])
            ready()
            temp(16500,"Native temperature grid · "+name)
            if key=="kepler-tuned":
                assert kernel.requests[-1]["irradiation"] and kernel.requests[-1]["distortion"]
        browser.close()
        print("Absolute-temperature control passed (detached, custom, contact, semi-detached, tuned KIC), with native release and export gating.")
finally:
    server.shutdown()

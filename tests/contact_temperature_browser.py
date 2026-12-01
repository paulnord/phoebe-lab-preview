"""A non-reference-temperature session must preview contact geometry on switch and drag."""
import json
import math
import os
from pathlib import Path
import time

from playwright.sync_api import sync_playwright, expect
from colab_ui_bridge_browser import launcher, ProbeKernel


class Recorder(ProbeKernel):
    def __init__(self):
        super().__init__()
        self.requests = []
    def stream(self, job_id, operation, payload):
        self.requests.append(payload["parameters"])
        time.sleep(.6)
        yield from super().stream(job_id, operation, payload)


root = Path(__file__).resolve().parents[1]
parameters = dict(contact=False, semidetached=False, donor="primary", inclination=71.441646,
    radius_primary=.30, radius_secondary=.26, fillout_factor=.25, temperature_ratio=.64,
    mass_ratio=.75, eccentricity=0, omega=90, period=1.1113636, epoch=54965.293490,
    distortion=False, irradiation=False, primary_mass=1.2, primary_teff=6213)
phases = [j/100-.5 for j in range(101)]
dataset = dict(name="KIC 9164694 parameter reproduction", synthetic=True, x_kind="phase",
    y_kind="flux", x=phases, y=[1-.2*math.exp(-(p/.08)**2) for p in phases])
session = dict(schema="phoebe-lab-session-v1", parameters=parameters, reset_parameters=parameters,
    dataset=dataset, quality="preview", tidal_phases=129)
fixture = dict(name="kic9164694-test.json", mimeType="application/json", buffer=json.dumps(session).encode())
kernel = Recorder()
server = launcher.start_lab(root/"site", kernel=kernel)
try:
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"),
                                     args=["--no-sandbox","--disable-dev-shm-usage"])
        page = browser.new_page()
        page.add_init_script("window.Worker=class {constructor(){throw Error('Unexpected browser PHOEBE worker')}};")
        page.goto(f"http://127.0.0.1:{server.server_address[1]}/")
        ready = lambda: expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
        ready()
        page.locator("#import-button").click()
        page.locator("#data-file").set_input_files(fixture)
        expect(page.locator("#dataset-name")).to_contain_text("KIC 9164694")
        ready()
        page.locator("#geometry-contact").evaluate("el=>el.click()")
        expect(page.locator("#chart-model-legend, .chart-legend").first).to_contain_text("Red · rough contact preview")
        ready()
        page.evaluate("""()=>{
          const stroke=CanvasRenderingContext2D.prototype.stroke;
          CanvasRenderingContext2D.prototype.stroke=function(...args){
            if(this.canvas.id==='light-curve' && this.strokeStyle==='#c43d3d')
                window.contactRed={dash:this.getLineDash(),filter:this.filter};
            return stroke.apply(this,args);
          };
        }""")
        slider=page.locator("#range-inclination")
        slider.dispatch_event("pointerdown")
        slider.evaluate("el=>{el.value=77.2;el.dispatchEvent(new Event('input'));}")
        expect(page.locator(".chart-legend")).to_contain_text("Red · rough contact preview")
        red=page.evaluate("window.contactRed")
        assert red["dash"]==[] and red["filter"].startswith("blur("),red
        expect(page.locator("#export-button")).to_be_disabled()
        slider.dispatch_event("pointerup")
        ready()
        p=kernel.requests[-1]
        assert p["contact"] and p["primary_teff"]==6213 and p["temperature_ratio"]==.64
        assert p["inclination"]==77.2 and p["period"]==1.1113636
        browser.close()
        print("Contact switch and fuzzy-red drag at KIC 9164694 parameters passed. Native request preserves inputs.")
finally:
    server.shutdown()

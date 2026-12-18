"""Verify gamma changes only the RV guide via the actual Colab browser transport."""
import json
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ProbeKernel, launcher

ROOT=Path(__file__).resolve().parents[1]

class GammaProbe(ProbeKernel):
    fail=False

    def stream(self,job_id,operation,payload):
        self.calls.append((job_id,operation))
        r=self.result(payload,operation=="fit")
        if operation=="fit":
            assert len(payload["rv_datasets"])==2
            assert payload["rv_datasets"][0]["x_kind"]=="time"
            assert payload["rv_datasets"][0]["y"]==[150.,-160.]
            assert payload["rv_datasets"][1]["y"]==[-170.,145.]
            r["fit"].update(joint=True,systemic_velocity_kms=23.125,reduced_chi2=1)
            yield {"type":"fit_parameters","parameters":r["parameters"]}
            if self.fail:
                yield {"type":"error","error":"Intentional gamma test failure."}
                return
        yield {"type":"result","result":r}

CAPTURE=r"""
window.Worker=class { constructor(){throw Error('browser fallback forbidden')} };
window.rvProbe={models:{},points:[]};
const c=CanvasRenderingContext2D.prototype;
for(const m of ['beginPath','moveTo','lineTo','arc','stroke','fill']){
  const original=c[m];
  c[m]=function(...args){
    if(this.canvas.id==='rv-curve'){
      if(m==='beginPath')this._rvFirst=null;
      if(['moveTo','arc'].includes(m)&&!this._rvFirst)this._rvFirst=args.slice(0,2);
      if(m==='stroke'&&['#5948bd','#087c83'].includes(this.strokeStyle))
        window.rvProbe.models[this.strokeStyle]=this._rvFirst;
      if(m==='fill'&&['#4936a0','#00656b'].includes(this.fillStyle))
        window.rvProbe.points.push(this._rvFirst);
    }
    return original.apply(this,args);
  };
}
"""

def main():
    kernel=GammaProbe();server=launcher.start_lab(ROOT/"site",kernel=kernel)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv("PHOEBE_CHROMIUM"),
                                     args=["--no-sandbox","--disable-dev-shm-usage"])
            p=browser.new_page(viewport={"width":1280,"height":960},accept_downloads=True)
            p.add_init_script(CAPTURE)
            errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
            p.goto(f"http://127.0.0.1:{server.server_address[1]}/")
            fit=p.locator("#fit-button");expect(fit).to_be_enabled(timeout=20000)
            expect(p.locator("#rv-gamma-control")).to_be_hidden()
            fit.click();p.locator("#joint-inputs summary").click()
            # The default light curve is phase-only; joint RVs can still be loaded in time.
            p.locator("#joint-rv-file").set_input_files({"name":"paired-rv.csv","mimeType":"text/csv",
                 "buffer":b"time,rv1,rv2,err1,err2\n0.18,150,-170,1,2\n0.36,-160,145,1,2\n"})
            expect(p.locator("#joint-use-rv")).to_be_checked()
            p.locator("#fit-dialog").get_by_role("button",name="Close fitting dialog").click()
            expect(p.locator("#rv-gamma-control")).to_be_visible()
            expect(p.locator("#rv-summary")).to_contain_text("4 measured velocities")
            before=p.evaluate("rvProbe")
            old_calls=list(kernel.calls)
            light=p.locator("#light-curve").evaluate("(canvas)=>canvas.toDataURL()")
            assert len(before["models"])==2 and len(before["points"][-4:])==4
            assert all(-1e4 < point[0] < 2e3 for point in before["points"][-4:]),before
            p.evaluate("window.rvProbe={models:{},points:[]}")
            slider=p.locator("#rv-gamma-slider");number=p.locator("#rv-gamma")
            slider.fill("12")
            expect(number).to_have_value("12")
            after=p.evaluate("rvProbe")
            delta=[after["models"][key][1]-before["models"][key][1] for key in before["models"]]
            assert delta[0]<-1 and abs(delta[0]-delta[1])<1e-9,delta
            assert after["points"]==before["points"][-4:],(before,after)
            assert p.locator("#light-curve").evaluate("(canvas)=>canvas.toDataURL()")==light
            assert kernel.calls==old_calls
            number.fill("-42.12345");number.dispatch_event("change")
            expect(number).to_have_value("-42.12345")
            assert abs(float(slider.input_value())+42.12345)<.051

            fit.click()
            p.get_by_role("button",name="Run local fit").click()
            expect(p.locator("#fit-result-button")).to_be_visible(timeout=20000)
            expect(number).to_have_value("23.125")
            number.fill("18.1234567");number.dispatch_event("change")
            expect(number).to_have_value("18.1234567")
            expect(p.locator("#fit-result-button")).to_be_visible()
            p.locator("#parameter-summary-button").click()
            expect(p.get_by_role("row",name="systemic_velocity",exact=False)).to_contain_text("23.125")
            p.get_by_role("button",name="Close parameter summary").click()
            p.locator("#print-report-button").click()
            expect(p.locator("#print-report-content")).to_contain_text("RV guide offset: 18.1234567 km/s")
            p.get_by_role("button",name="Close print report").click()

            kernel.fail=True
            fit.click();p.get_by_role("button",name="Run local fit").click()
            expect(p.get_by_role("status").filter(has_text="Intentional gamma test failure.").first).to_be_visible(timeout=20000)
            expect(number).to_have_value("18.1234567")
            with p.expect_download() as dl:p.locator("#save-button").click()
            saved=json.loads(dl.value.path().read_text())
            assert saved["schema"]=="phoebe-lab-session-v1"
            assert saved["dataset"]["radial_velocity"]["rows"][0]==[.18,150.,-170.,1.,2.]
            assert saved["dataset"]["radial_velocity"]["gamma"]==18.1234567
            assert saved["dataset"]["radial_velocity"]["use_shared_ephemeris"]
            # Reload after changing the model context; restored phase photometry uses its saved shared clock.
            p.reload();expect(fit).to_be_enabled(timeout=20000)
            expect(p.locator("#rv-gamma-control")).to_be_hidden()
            p.locator("#import-button").click()
            p.locator("#data-file").set_input_files({"name":"restored.json","mimeType":"application/json","buffer":json.dumps(saved).encode()})
            expect(number).to_have_value("18.1234567")
            expect(p.locator("#rv-gamma-control")).to_be_visible()
            assert not errors,errors
            print("PASS: optional gamma controls, joint time-to-phase RVs, both curves only, no LC/native calls, successful and failed fit isolation, saved session, printed RV guide")
            browser.close()
    finally:
        launcher.stop_lab()

if __name__=="__main__":
    main()

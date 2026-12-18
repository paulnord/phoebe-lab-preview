"""Exercise the workbench's accepted joint-fit dataset viewer via the Colab bridge."""
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ProbeKernel, launcher

ROOT=Path(__file__).resolve().parents[1]

class SeriesProbe(ProbeKernel):
    def stream(self,job_id,operation,payload):
        self.calls.append((job_id,operation))
        r=self.result(payload,operation=="fit")
        if operation=="fit":
            phases=r["phases"]
            r["fit"].update(joint=True,reduced_chi2=1.2,systemic_velocity_kms=23.5)
            r["photometry"]=[
                {"label":d["label"],"passband":d["observed_passband"],"phases":phases,
                 "model":[v+(.04 if i else 0) for v in r["model"]],
                 "instantaneous_display":bool(i),"comparison":{"phase":[-.4,-.1,.3],"flux":[.9,1.1,.95],
                    "sigma":[.01,.02,.03],"residual":[.03,-.01,.02],"rms":.023}}
                for i,d in enumerate(payload["datasets"])
            ]
            r["radial_velocity"]=[
                {"label":d["label"],"component":d["component"],"phases":phases,"model":[i*50+v*100 for v in phases],
                 "phase":[-.4,-.1,.3],"velocity":[i*50-42,i*50-7,i*50+28],"residual":[-2.,3.,-2.],
                 "sigma":[1.,1.,1.],"rms":2.38} for i,d in enumerate(payload["rv_datasets"])]
            yield {"type":"fit_parameters","parameters":r["parameters"]}
        yield {"type":"result","result":r}

def main():
    kernel=SeriesProbe();server=launcher.start_lab(ROOT/"site",kernel=kernel)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv("PHOEBE_CHROMIUM"),args=["--no-sandbox","--disable-dev-shm-usage"])
            p=browser.new_page(viewport={"width":1280,"height":960})
            p.add_init_script("window.Worker=class {constructor(){throw Error('browser fallback forbidden')}};")
            errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
            p.goto(f"http://127.0.0.1:{server.server_address[1]}/")
            fit=p.locator("#fit-button");expect(fit).to_be_enabled(timeout=20000)
            view=p.locator("#joint-series-inspector");pclock=p.locator("#joint-series-choice")
            expect(view).to_be_hidden()
            fit.click();p.locator("#joint-inputs summary").click();p.locator("#joint-native-preset").click()
            expect(fit).to_be_enabled(timeout=20000)
            fit.click();p.get_by_role("button",name="Run local fit").click()
            expect(view).to_be_visible(timeout=20000)
            expect(pclock).to_have_value("workbench")
            expect(p.locator("#joint-series-charts")).to_be_hidden()
            expect(pclock.locator("option")).to_have_count(5)
            frozen_calls=list(kernel.calls)
            light=p.locator("#light-curve").evaluate("(node)=>node.toDataURL()")
            base_title=p.locator("#dataset-name").text_content()
            mass_value=p.locator("#number-primary_mass").input_value()
            pclock.select_option("lc-1")
            expect(p.locator("#joint-series-title")).to_contain_text("Johnson B")
            expect(p.locator("#joint-series-meta")).to_contain_text("residuals use individual exposures")
            expect(p.locator("#joint-series-model-plot")).to_contain_text("normalized flux")
            expect(p.locator("#joint-series-residual-plot")).to_contain_text("Observed − model")
            shift=p.locator("#joint-series-model-plot svg")
            expect(shift).to_contain_text("0.75")
            pclock.select_option("rv-1")
            expect(p.locator("#joint-series-title")).to_contain_text("Secondary radial velocity")
            expect(p.locator("#joint-series-meta")).to_contain_text("2.38 km/s")
            expect(p.locator("#joint-series-model-plot")).to_contain_text("km/s")
            expect(p.locator("#joint-series-residual-plot")).to_contain_text("km/s")
            rv_path=p.locator("#joint-series-model-plot svg g > path").first.get_attribute("d")
            p.locator("#rv-gamma").fill("55")
            p.locator("#rv-gamma").dispatch_event("change")
            assert p.locator("#joint-series-model-plot svg g > path").first.get_attribute("d")==rv_path
            assert p.locator("#dataset-name").text_content()==base_title
            expect(p.locator("#number-primary_mass")).to_have_value(mass_value)
            assert p.locator("#light-curve").evaluate("(node)=>node.toDataURL()")==light
            p.locator("#plot-settings summary").click()
            p.locator("#show-shiftedPhase").uncheck()
            expect(shift).to_contain_text("0.50")
            expect(shift).not_to_contain_text("0.75")
            assert list(kernel.calls)==frozen_calls
            p.set_viewport_size({"width":400,"height":850})
            p.get_by_role("button",name="Plots",exact=True).click()
            expect(view).to_be_visible()
            body_width=p.locator("#workbench-plots").evaluate("(node)=>node.clientWidth")
            plot_width=shift.bounding_box()["width"]
            assert 0<plot_width<=body_width
            p.set_viewport_size({"width":1280,"height":960})
            n=p.locator("#number-primary_mass");n.fill("1.50");n.dispatch_event("change")
            expect(view).to_be_hidden()
            expect(p.locator("#joint-series-model-plot svg")).to_have_count(0)
            assert not errors,errors
            print("PASS: joint-fit chooser, alternate photometry and RV model/residuals, phase window, responsive layout, no recalculation, stale clearing")
            browser.close()
    finally:
        launcher.stop_lab()

if __name__=="__main__":
    main()

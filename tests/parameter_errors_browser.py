"""Verify fit-report rendering and downloads through the actual Colab browser transport."""
import json
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ProbeKernel, launcher

ROOT=Path(__file__).resolve().parents[1]

class ReportProbe(ProbeKernel):
    def stream(self,job_id,operation,payload):
        r=self.result(payload,operation=="fit")
        if operation=="fit":
            r["fit"].update(joint=True, reduced_chi2=78.0,systemic_velocity_kms=23.125,
                uncertainty={"status":"available","method":"local_linearized","noise":"provided_sigma",
                  "parameters":["primary_mass","primary_teff","epoch"],"standard_errors":[.02,48,.00001],"rank":3})
            yield {"type":"fit_parameters","parameters":r["parameters"]}
        yield {"type":"result","result":r}

def main():
    kernel=ReportProbe();server=launcher.start_lab(ROOT/"site",kernel=kernel)
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv("PHOEBE_CHROMIUM"),
                                     args=["--no-sandbox","--disable-dev-shm-usage"])
            p=browser.new_page(viewport={"width":1280,"height":900},accept_downloads=True)
            p.add_init_script("window.Worker=class {constructor(){throw Error('browser fallback forbidden')}}; Object.defineProperty(navigator,'clipboard',{value:{writeText:()=>Promise.reject(Error('clipboard disabled for test'))}});")
            errors=[];p.on("pageerror",lambda e:errors.append(str(e)))
            p.goto(f"http://127.0.0.1:{server.server_address[1]}/")
            fit=p.locator("#fit-button");expect(fit).to_be_enabled(timeout=20000)
            fit.click();p.locator("#joint-inputs summary").click();p.locator("#joint-native-preset").click()
            expect(fit).to_be_enabled(timeout=20000)
            fit.click()
            for id in ["#joint-fit-epoch","#joint-fit-teff","#joint-fit-mass"]: p.locator(id).check()
            p.get_by_role("button",name="Run local fit").click()
            expect(p.locator("#fit-result-button")).to_be_visible(timeout=20000)
            p.locator("#parameter-summary-button").click()
            panel=p.locator("#parameter-dialog")
            expect(panel.get_by_role("row",name="primary_temperature",exact=False)).to_contain_text("±48")
            expect(panel.get_by_role("row",name="primary_mass",exact=False)).to_contain_text("±0.02")
            expect(panel.get_by_role("row",name="systemic_velocity",exact=False)).to_contain_text("Unavailable")
            expect(panel.get_by_role("row",name="period",exact=False)).to_contain_text("held fixed")
            expect(panel.locator("#parameter-fit-warning")).to_contain_text("residuals are much larger")
            p.locator("#copy-parameters-excel").click()
            expect(panel.locator("#parameter-copy-fallback")).to_be_visible()
            tsv=panel.locator("#parameter-copy-text").input_value()
            assert "primary_temperature\t6600\tK\tfitted\t48\tavailable" in tsv
            assert "Fit uncertainty warning" in tsv
            with p.expect_download() as dl:
                p.locator("#download-parameters-dialog").click()
            doc=json.loads(dl.value.path().read_text())
            assert doc["fit"]["reduced_chi2"]==78.0 and doc["fit"]["uncertainties"]["standard_errors"]==[.02,48,.00001]
            assert next(r for r in doc["model"]["parameters"] if r["name"]=="primary_temperature")["standard_error"]==48
            panel.get_by_role("button",name="Close parameter summary").click()
            p.locator("#print-report-button").click()
            printed=p.locator("#print-report-content")
            expect(printed).to_contain_text("±48")
            expect(printed).to_contain_text("combined reduced χ²: 78")
            expect(printed).to_contain_text("residuals are much larger")
            with p.expect_download() as dl:
                p.locator("#print-report-save").click()
            html=dl.value.path().read_text()
            assert "±48" in html and "Std. error (1σ)" in html and "residuals are much larger" in html
            p.locator("#print-report-dialog").get_by_role("button",name="Close print report").click()
            slider=p.locator("#number-primary_teff")
            slider.fill("6700");slider.press("Tab")
            p.locator("#parameter-summary-button").click()
            expect(panel.locator("#parameter-fit-warning")).to_be_hidden()
            expect(panel.get_by_role("row",name="primary_temperature",exact=False)).not_to_contain_text("±48")
            expect(panel.get_by_role("row",name="systemic_velocity",exact=False)).to_have_count(0)
            assert not errors,errors
            print("PASS: native bridge report, TSV, JSON, printable HTML, and stale-fit invalidation")
            browser.close()
    finally:
        launcher.stop_lab()

if __name__=="__main__":
    main()

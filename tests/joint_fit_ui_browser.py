"""Exercise expanded fit UI through the real Colab HTTP bridge (deterministic engine)."""
from __future__ import annotations

import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ProbeKernel, launcher

ROOT = Path(__file__).resolve().parents[1]


class JointProbe(ProbeKernel):
    def __init__(self):
        super().__init__()
        self.requests = []
        self.fail = False

    def stream(self, job_id, operation, payload):
        self.requests.append((operation, payload))
        r = self.result(payload, operation == "fit")
        if payload["dataset"].get("exposure_seconds"):
            r["instantaneous_display"] = True
        r["comparison"]["phase"] = [((x + 0.5) % 1) - 0.5 for x in payload["dataset"]["x"]]
        if operation == "fit":
            r["parameters"]["primary_teff"] = 7050 if self.fail else 6500
            yield {"type":"fit_parameters","parameters":r["parameters"]}
            if self.fail:
                yield {"type":"error","error":"Intentional joint-fit failure."}
                return
            r["fit"].update(
                joint=True, reduced_chi2=1.0, systemic_velocity_kms=23.0,
                uncertainty={"status":"available","parameters":["primary_teff","epoch"],
                             "standard_errors":[45.0,0.0001],"correlation":[[1,-.3],[-.3,1]],
                             "method":"local_linearized","rank":2,"noise":"provided_sigma"})
            r["photometry"] = [
                {"label":d.get("label"),"passband":d["observed_passband"],"model":r["model"],
                 "phases":r["phases"],"comparison":{"phase":[0,.1,.2],"flux":[.9,1,.99],"rms":.012}}
                for d in payload["datasets"]]
            r["radial_velocity"] = [
                {"label":d.get("label"),"component":d["component"],"phases":r["phases"],
                 "model":[23.0]*len(r["phases"]),"phase":[0.0,.2],"velocity":d["y"],"rms":1.2}
                for d in payload["rv_datasets"]]
        yield {"type":"result","result":r}


def csv(*, errors=True):
    header = "time,flux,sigma,exposure_seconds" if errors else "time,flux,exposure_seconds"
    rows = [
        f"2450000.{5*i:02d},{0.91+(i%3)*.02},"
        + (".001," if errors else "") + str(30+2*i) for i in range(8)
    ]
    return (header+"\n"+"\n".join(rows)).encode()


def main():
    kernel = JointProbe()
    server = launcher.start_lab(ROOT/"site", kernel=kernel)
    errors = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, executable_path=os.getenv("PHOEBE_CHROMIUM"),
                                         args=["--no-sandbox","--disable-dev-shm-usage"])
            page = browser.new_page(viewport={"width":1280,"height":900}, accept_downloads=True)
            page.add_init_script("window.Worker=class {constructor(){throw Error('browser fallback forbidden')}};")
            page.on("pageerror", lambda e:errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_address[1]}/")
            expect(page.locator("#fit-button")).to_be_enabled(timeout=20000)
            page.locator("#import-button").click()
            page.locator("#data-file").set_input_files({"name":"v-photometry.csv","mimeType":"text/csv","buffer":csv()})
            page.locator("#import-passband").select_option("Johnson:V")
            expect(page.locator("#import-exposure-column")).to_have_value("3")
            page.locator("#import-third-light").fill("4")
            page.locator("#load-file-button").click()
            expect(page.locator("#fit-button")).to_be_enabled(timeout=20000)

            page.locator("#fit-button").click()
            page.locator("#joint-inputs summary").click()
            page.locator("#joint-lc-file").set_input_files({"name":"b-photometry.csv","mimeType":"text/csv","buffer":csv(errors=False)})
            page.locator("#joint-lc-passband").select_option("Johnson:B")
            page.locator("#joint-lc-sigma").fill(".002")
            page.locator("#joint-lc-dilution").fill("7")
            page.locator("#joint-add-lc").click()
            expect(page.locator("#joint-data-list")).to_contain_text("individual exposures")
            page.locator("#joint-rv-file").set_input_files({"name":"combined-rv.csv","mimeType":"text/csv",
                "buffer":b"time,rv1,rv2,err1,err2\n2450000,23,23,1,2\n2450000.25,90,-60,,2\n"})
            expect(page.locator("#joint-use-rv")).to_be_checked()
            expect(page.locator("#joint-fit-epoch")).to_be_enabled()
            expect(page.locator("#joint-fit-mass")).to_be_enabled()
            page.locator("#joint-fit-epoch").check()
            page.locator("#joint-fit-mass").check()
            page.locator("#joint-fit-teff").check()
            page.locator("#joint-teff-min").fill("5700")
            page.locator("#joint-teff-max").fill("7100")
            page.get_by_role("button",name="Run local fit").click()
            expect(page.locator("#fit-error")).to_contain_text("primary velocities need positive errors")
            page.locator("#joint-rv-sigma1").fill("1.5")
            page.locator("#joint-teff-min").fill("6500")
            page.get_by_role("button",name="Run local fit").click()
            expect(page.locator("#fit-error")).to_contain_text("span the current temperature")
            page.locator("#joint-teff-min").fill("5700")
            page.get_by_role("button",name="Run local fit").click()
            expect(page.locator("#fit-result-button")).to_be_visible(timeout=20000)
            expect(page.locator("#rv-joint-guide-note")).to_contain_text("native joint-fit velocities")
            expect(page.locator("#orbit-summary-note")).to_contain_text("joint fit")
            payload=next(v for k,v in reversed(kernel.requests) if k=="fit")
            assert payload["primary_teff_bounds"]==[5700,7100]
            assert {"primary_teff","epoch","primary_mass"}.issubset(payload["fit"])
            d0,d1=payload["datasets"]
            assert [d["observed_passband"] for d in [d0,d1]]==["Johnson:V","Johnson:B"]
            assert d0["third_light_fraction"]==.04 and d1["third_light_fraction"]==.07
            assert d0["exposure_seconds"]==d1["exposure_seconds"]==[30+2*i for i in range(8)]
            assert d1["sigma"]==[.002]*8
            assert [d["sigma"] for d in payload["rv_datasets"]]==[[1,1.5],[2,2]]
            page.locator("#fit-result-button").click()
            expect(page.locator("#fit-result-body")).to_contain_text("± 45")
            expect(page.locator("#fit-result-body")).to_contain_text("23 km/s")
            expect(page.locator("#fit-result-body select option")).to_have_count(4)
            page.locator("#fit-result-body select").select_option("3")
            expect(page.locator("#fit-result-body")).to_contain_text("RMS 1.2 km/s")
            page.locator("#fit-result-dialog").get_by_role("button",name="Close fit results").click()
            expect(page.locator("#number-primary_teff")).to_have_value("6500")
            kernel.fail = True
            page.locator("#fit-button").click()
            page.get_by_role("button",name="Run local fit").click()
            expect(page.get_by_role("status").filter(has_text="Intentional joint-fit failure.").first).to_be_visible(timeout=20000)
            expect(page.locator("#number-primary_teff")).to_have_value("6500")
            expect(page.locator("#fit-button")).to_be_enabled()
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown();server.server_close()


if __name__=="__main__":
    main()

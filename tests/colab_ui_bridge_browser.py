"""Prove the shared browser UI routes Compute and Fit through the Colab Python bridge.

This is a fast transport test.  The Python-side kernel returns deterministic
native-shaped results; separate native-PHOEBE tests validate the scientific
wrapper itself.  Browser Worker construction is made fatal so any fallback is
observable.
"""
from __future__ import annotations

import importlib.util
import json
import math
import os
from pathlib import Path
import sys
import threading

from playwright.sync_api import sync_playwright,expect

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("phoebe_lab_colab", ROOT / "notebooks" / "phoebe_lab_colab.py")
launcher = importlib.util.module_from_spec(spec); spec.loader.exec_module(launcher)


class ProbeKernel:
    def __init__(self): self.calls=[];self.worker_requests=[];self.cap=1
    def status(self): return {"backend":"native-python","version":"2.5.4","runtime":"probe Python","pid":123,
                              "environment":{"python":"3.12.0","phoebe":"2.5.4","numpy":"2.0.2","scipy":"1.15.3","astropy":"7.1.0","matplotlib":"3.11.2","passband":"Johnson:V","passband_sha256":"abc123","passband_bytes":14719680},
                              "cpu_capacity":{"affinity_cpus":4,"cgroup_quota_cpus":2.0,"usable_cpu_equivalents":2.0},
                              "supported_workers":self.cap}
    def cancel(self,job_id): self.calls.append(("cancel",job_id))
    def run(self,job_id,operation,payload):
        if operation!="surface":raise AssertionError(f"unexpected non-stream operation {operation}")
        p=payload["parameters"];triangles=payload["triangles"]
        if p["contact"]:
            mesh={"schema":1,"source":"native PHOEBE 2.5.4 probe","geometry":"contact","donor":"primary",
                  "frame":"primary_origin","neck":.5,"phase":0,"triangles_requested":triangles,"triangles_actual":triangles,
                  "components":[
                    {"name":"primary","triangles":[[[0,-.2,0],[.5,-.08,.08],[.5,.08,.08]],[[0,-.2,0],[.5,.08,.08],[0,.2,0]]]},
                    {"name":"secondary","triangles":[[[.5,-.08,.08],[1,-.2,0],[1,.2,0]],[[.5,-.08,.08],[1,.2,0],[.5,.08,.08]]]}]}
        else:
            mesh={"schema":1,"source":"native PHOEBE 2.5.4 probe","geometry":"semi","donor":p["donor"],
                  "frame":"component_local","phase":0,"triangles_requested":triangles,"triangles_actual":triangles,
                  "components":[
                    {"name":"primary","triangles":[[[.45,-.08,0],[.45,.08,0],[-.32,0,.16]],[[.45,-.08,0],[-.32,0,-.16],[-.32,0,.16]]]},
                    {"name":"secondary","triangles":[[[.18,-.05,0],[.18,.05,0],[-.16,0,.1]],[[.18,-.05,0],[-.16,0,-.1],[-.16,0,.1]]]}]}
        self.calls.append((job_id,operation,triangles))
        return {"value":mesh,"runtime":self.status()}

    @staticmethod
    def result(payload,fit=False):
        phases=[-.5+i/64 for i in range(65)]
        model=[1-.25*math.exp(-((phase/.055)**2))-.08*math.exp(-(((abs(phase)-.5)/.07)**2)) for phase in phases]
        dataset=payload["dataset"];observed=list(dataset["y"]);data_phase=list(dataset["x"])
        parameters=dict(payload["parameters"])
        comparison={"phase":data_phase,"flux":observed,"model_at_data":observed,
                    "residual":[0.0]*len(observed),"rms":0.0,"reduced_chi2":0.0}
        answer={"parameters":parameters,"phases":phases,"model":model,"comparison":comparison,
                "passband":parameters.get("model_passband", dataset.get("live_blackbody_passband","Johnson:V")),
                "integration_seconds":dataset.get("integration_seconds",0),
                "quality":payload.get("quality","preview"),"seconds":.01,
                "runtime":"Colab native Python","native_python":True}
        if fit:answer["fit"]={"parameters":list(payload["fit"]),"objective_phases":payload["fit_phases"],
                              "evaluations":1,"converged":True}
        return answer

    def stream(self,job_id,operation,payload):
        self.calls.append((job_id,operation))
        self.worker_requests.append((operation,payload.get("workers")))
        print(f"PYTHON_BRIDGE operation={operation} job={job_id}",flush=True)
        result=self.result(payload,operation=="fit")
        if operation=="fit":yield {"type":"fit_parameters","parameters":result["parameters"]}
        yield {"type":"partial","phases":result["phases"],"model":result["model"],"target":65,
               "passband":result["passband"],"integration_seconds":result.get("integration_seconds",0)}
        yield {"type":"result","result":result}


def main():
    kernel=ProbeKernel();kernel.cap=4;server=launcher.start_lab(ROOT / "site",kernel=kernel,joint_hot=True)
    url=f"http://127.0.0.1:{server.server_address[1]}/"
    try:
        with sync_playwright() as pw:
            launch={"headless":True,"args":["--no-sandbox","--disable-dev-shm-usage"]}
            if os.environ.get("PHOEBE_CHROMIUM"):launch["executable_path"]=os.environ["PHOEBE_CHROMIUM"]
            browser=pw.chromium.launch(**launch)
            page=browser.new_page(viewport={"width":1280,"height":900})
            page.add_init_script("window.Worker=class {constructor(){throw Error('browser Worker fallback forbidden by probe')}};")
            errors=[];page.on("pageerror",lambda error:errors.append(str(error)))
            page.goto(url)
            assert page.evaluate("globalThis.PHOEBE_COLAB_NATIVE.jointHot") is True
            startup = page.locator("#plot-placeholder").text_content()
            assert "Preparing a real PHOEBE model" in startup
            assert "this computer" not in startup.casefold()
            page.locator("#engine-pill").get_by_text("Colab native engine ready").wait_for(timeout=15000)
            expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
            assert any(operation=="compute" for _,operation,*_extra in kernel.calls if operation!="cancel")
            assert "Colab Python runtime" in page.locator("#engine-runtime").inner_text()
            calls_before_heat = list(kernel.calls)
            page.locator(".orbit-launch").click()
            heat = page.locator("#orbit-heat")
            expect(heat).not_to_be_checked()
            expect(page.locator("#orbit-scale-controls")).to_be_hidden()
            heat.check()
            expect(page.locator("#orbit-heat-legend")).to_be_visible()
            page.locator("#orbit-heat-palette").select_option("rainbow")
            page.locator("#orbit-heat-scale").select_option("rise")
            expect(page.locator("#orbit-heat-caption")).to_contain_text("rise above")
            page.locator("#orbit-heat-gamma").fill(".6")
            expect(page.locator("#orbit-heat-gamma-value")).to_have_text("0.60")
            legend = page.locator("#orbit-heat-legend").inner_text()
            page.locator("#orbit-phase").fill(".55")
            expect(page.locator("#orbit-heat-legend")).to_have_text(legend)
            heat.uncheck()
            expect(page.locator("#orbit-heat-legend")).to_be_hidden()
            page.locator("#orbit-close").click()
            assert kernel.calls == calls_before_heat
            page.get_by_role("button", name="How it works").click()
            guide = page.get_by_role("dialog", name="How it works")
            expect(guide.get_by_role("heading", name="Instant Preview", exact=True)).to_be_visible()
            expect(guide.get_by_role("list", name="Preview colors").locator("li")).to_have_count(3)
            expect(guide).to_contain_text("check eclipse depth and timing")
            expect(guide).to_contain_text("Fourier coefficients")
            expect(guide.locator("#guide-runtime")).to_contain_text("native Python process")
            page.get_by_role("button", name="Close guide").click()
            expect(guide).to_be_hidden()
            physics = page.locator("#workbench-controls #effects")
            compute = page.locator("#workbench-results .fit-card #compute-settings")
            expect(physics.locator("summary")).to_have_text("Surface physics")
            expect(physics.locator("#distortion, #irradiation, #hot-atmosphere")).to_have_count(3)
            expect(physics.locator("#tidal-phases, #surface-workers")).to_have_count(0)
            expect(compute.locator("summary")).to_have_text("Compute settings")
            expect(compute.locator("#tidal-phases")).to_be_hidden()
            compute.locator("summary").click()
            expect(compute.locator("#tidal-phases")).to_be_visible()
            assert compute.locator("#tidal-phases").input_value() == "129"
            workers = compute.locator("#surface-workers")
            expect(workers).to_be_visible()
            assert workers.input_value()=="4"
            assert kernel.worker_requests[0]==("compute",4)
            workers.evaluate("(s) => {s.value='2';s.dispatchEvent(new Event('change'));}")
            page.get_by_role("button",name="Refined",exact=True).click()
            page.wait_for_function("document.querySelector('#export-button').disabled")
            expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
            assert workers.input_value()=="2" and kernel.worker_requests[-1]==("compute",2)

            assert page.locator("#window-button").is_disabled()
            assert "no longer provides a reliable" in page.locator("#window-button").get_attribute("title")

            def load_observations(name,period,epoch,count):
                page.locator("#import-button").click()
                page.locator("#data-file").set_input_files(str(ROOT/"site"/"examples"/name))
                page.locator("#import-options").wait_for(state="visible")
                assert page.locator("#x-kind").input_value()=="time"
                assert page.locator("#y-kind").input_value()=="magnitude"
                assert page.locator("#sigma-column").input_value()=="none"
                page.locator("#import-period").fill(str(period));page.locator("#import-epoch").fill(str(epoch))
                page.locator("#load-file-button").click()
                page.locator("#dataset-description").get_by_text(f"{count} points",exact=False).wait_for()

            load_observations("observed-gsc3822-1056-johnson-v.csv",.30989069,2450495.5212,271)
            page.locator("#geometry-contact").evaluate("e=>e.click()")
            load_observations("observed-sz-her-johnson-v.csv",.8180837,2454588.167997,437)
            page.locator("#geometry-semi").evaluate("e=>e.click()");page.locator("#donor").select_option("secondary")

            # A denied iframe fullscreen request is reported and cannot alter routing.
            page.evaluate("Object.defineProperty(document.documentElement,'requestFullscreen',{configurable:true,value:()=>Promise.reject(new Error('denied'))})")
            page.locator("#fullscreen-button").click()
            page.get_by_text("Fullscreen was blocked",exact=False).wait_for(timeout=5000)
            assert any(operation=="compute" for _,operation,*_extra in kernel.calls if operation!="cancel")

            expect(page.locator("#fit-button")).to_be_enabled(timeout=15000)
            page.locator("#fit-button").click()
            page.locator("#fit-form button[type=submit]").click()
            expect(page.locator("#model-status-text")).to_contain_text("Local fit complete",timeout=15000)
            assert any(operation=="fit" for _,operation,*_extra in kernel.calls if operation!="cancel")
            page.locator("#figure-export-button").click()
            page.locator("#figure-observations").uncheck()
            page.locator("#figure-residuals").uncheck()
            page.locator("#figure-legend").uncheck()
            page.locator("#figure-size").select_option("720x540")
            with page.expect_download() as figure_download:
                page.locator("#download-figure-svg").click()
            figure=figure_download.value.path().read_text()
            assert "<svg" in figure and "Authoritative PHOEBE model" in figure
            assert "Colab native Python" in figure and "Residual (observed - model)" not in figure
            page.locator("#figure-observations").check();page.locator("#figure-residuals").check();page.locator("#figure-legend").check()
            page.locator("#figure-size").select_option("960x720");page.locator("#figure-png-scale").select_option("2")
            with page.expect_download() as png_download:
                page.locator("#download-figure-png").click()
            assert png_download.value.path().read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            with page.expect_download() as pdf_download:
                page.locator("#download-figure-pdf").click()
            pdf=pdf_download.value.path().read_bytes()
            assert pdf.startswith(b"%PDF-1.4") and pdf.rstrip().endswith(b"%%EOF")
            page.locator("#figure-dialog .close-dialog").click()
            with page.expect_download() as parameter_download:
                page.locator("#parameter-export-button").click()
            parameters=json.loads(parameter_download.value.path().read_text())
            assert parameters["export_kind"]=="native_fit_result"
            assert parameters["authority"]["authoritative"] is True
            assert "inclination" in parameters["fit"]["parameters"]
            page.locator("#parameter-summary-button").click()
            assert page.locator("#parameter-table-body tr").count()>5
            page.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:()=>Promise.reject(new Error('denied'))}})")
            page.locator("#copy-parameters-excel").click()
            fallback=page.locator("#parameter-copy-text")
            expect(fallback).to_be_visible(timeout=3000)
            assert fallback.input_value().replace("\r\n","\n").startswith("Parameter\tValue\tUnit\tRole\n")
            assert "mass_ratio\t" in fallback.input_value()
            page.locator("#parameter-dialog .close-dialog").click()

            # During an active edit the exact curve/figure are stale, while the
            # parameter record remains available as an explicitly unfitted snapshot.
            slider=page.locator("#range-inclination");slider.dispatch_event("pointerdown")
            slider.evaluate("s=>{s.value='80';s.dispatchEvent(new Event('input',{bubbles:true}))}")
            assert page.locator("#figure-export-button").is_disabled()
            assert page.locator("#export-button").is_disabled()
            assert page.locator("#parameter-export-button").is_enabled()
            with page.expect_download() as snapshot_download:
                page.locator("#parameter-export-button").click()
            snapshot=json.loads(snapshot_download.value.path().read_text())
            assert snapshot["export_kind"]=="unfitted_parameter_snapshot"
            assert snapshot["authority"]["authoritative"] is False and snapshot["statistics"] is None
            slider.dispatch_event("pointerup")
            assert "Colab native engine ready" in page.locator("#engine-pill").inner_text()
            assert not errors,errors
            browser.close()
    finally: launcher.stop_lab()
    print("Real Chromium shared UI routed Compute and Fit to the Python bridge; browser Worker fallback was impossible.")


def serve_probe(native=False):
    server=launcher.start_lab(ROOT / "site",kernel=None if native else ProbeKernel())
    label="PHOEBE_COLAB_NATIVE" if native else "PHOEBE_COLAB_PROBE"
    print(f"{label}=http://127.0.0.1:{server.server_address[1]}/",flush=True)
    try:threading.Event().wait()
    finally:launcher.stop_lab()


if __name__=="__main__":
    if "--serve-native" in sys.argv:serve_probe(True)
    elif "--serve" in sys.argv:serve_probe(False)
    else:main()

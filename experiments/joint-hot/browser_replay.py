"""Replay actual workbench routes and measure real sliders with a native handoff probe."""
import argparse
import shutil
from urllib.parse import urlsplit
from unittest.mock import patch
from joint_context import *
sys.path.insert(0,str(ROOT/"tests"))
import browser_check as survey
from colab_ui_bridge_browser import launcher
from ordinary_preview_browser import NativeProbe
from playwright.sync_api import expect, sync_playwright

def panels():
    target=OUT/"browser"
    target.mkdir(exist_ok=True)
    for name in ("sweeps-designs","micro-designs","baseline-lock","design-lock"):
        shutil.copyfile(BRIDGE/"results"/(name+".json"),target/(name+".json"))
    survey.OUT,survey.REPO=target,ROOT
    original=survey.Server
    switch="""
globalThis.prepareComparison=async function(){
  const config=globalThis.PHOEBE_COLAB_NATIVE;
  config.jointHot=false;
  const old=await loadHotWidePreview();
  config.jointHot=true;
  const joint=await loadHotWidePreview();
  hotPreviewSpecs=(await (await fetch('/examples/hot-preview-models.json')).json()).models;
  ordinaryPredictor=await (await import('/experiment/ordinary/preview.mjs')).loadOrdinaryPreview();
  Object.defineProperty(globalThis,'bridgeOn',{set(on){config.jointHot=on;hotWidePreview=on?joint:old;}});
  globalThis.bridgeOn=false;
};
"""
    class Server(original):
        def do_GET(self):
            if urlsplit(self.path).path!="/assets/app.js": return super().do_GET()
            data=((ROOT/"site/assets/app.js").read_text()+survey.old_harness.HOOK+switch+
                  survey.HOOK[survey.HOOK.index("globalThis.dragSurvey="):]).encode()
            self.send_response(200);self.send_header("Content-Type","text/javascript")
            self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
    survey.Server=Server
    survey.run()
    report=read(target/"browser-results.json")
    assert sum(v["identical"] for v in report["ordinary"].values())==1746
    scored=rows(OUT/"replay-scores.jsonl.gz")
    for r in scored:
        if r["panel"] not in ("sweep","sweep-atlas"): continue
        route="M31" if r["panel"]=="sweep" else "original"
        entry=report["tiers"]["/".join((r["design"],r["mode"],route))]
        for ui,numeric in (("candidate","joint"),("baseline","baseline")):
            assert (entry[ui]["tier"] or "blank")==r[numeric]["tier"],r["id"]
    print("All 600 browser sweep routes matched the numerical replay and all 1,746 ordinary outputs were identical.")

def sliders():
    tables={k:{"sha256":v["sha256"],"timestamp":v["timestamp"]} for k,v in read(BRIDGE/"results/official-fingerprints.json").items()}
    executable=os.environ.get("PHOEBE_CHROMIUM")
    if not executable:
        executable=str(Path.home()/"phoebe-ordinary-training/runs/browser/chromium_headless_shell-1255/chrome-headless-shell-linux64/chrome-headless-shell")
    measurements=[]
    with patch.dict(os.environ,PHOEBE_HOT_PASSBAND_METADATA=json.dumps(tables)):
        kernel=NativeProbe();server=launcher.start_lab(ROOT/"site",kernel=kernel)
        try:
            with sync_playwright() as pw:
                browser=pw.chromium.launch(executable_path=executable,args=["--no-sandbox","--disable-dev-shm-usage"])
                for enabled in (False,True):
                    page=browser.new_page(viewport={"width":1280,"height":900})
                    requests,errors=[],[]
                    page.on("request",lambda r:requests.append(r.url))
                    page.on("pageerror",lambda e:errors.append(str(e)))
                    def observe(route):
                        response=route.fetch()
                        config="globalThis.PHOEBE_COLAB_NATIVE.jointHot=true;\n" if enabled else ""
                        hook="\nglobalThis.hotState=()=>({tier:dragView?.previewConfidence??null,joint:!!dragView?.jointHot,loaded:!!hotWidePreview});"
                        route.fulfill(response=response,body=config+response.text()+hook)
                    page.route("**/assets/app.js*",observe)
                    page.goto(f"http://127.0.0.1:{server.server_port}/?example=observed-m31")
                    expect(page.locator("#dataset-name")).to_contain_text("Johnson V model proxy")
                    expect(page.locator("#export-button")).to_be_enabled(timeout=30000)
                    page.wait_for_function("globalThis.hotState?.().loaded")
                    for atm in ("tmap_sdO","blackbody"):
                        if atm=="blackbody":
                            page.locator("#hot-atmosphere").select_option(atm,force=True)
                            expect(page.locator("#export-button")).to_be_enabled(timeout=30000)
                        for key,center,step in (("inclination",75.5,.15),("radius_primary",.41177,.0005)):
                            values=[center+(j-6)*step for j in range(13)]
                            result=page.evaluate("""async({key,values})=>{
                              const el=document.querySelector('#range-'+key),out=[];
                              el.dispatchEvent(new PointerEvent('pointerdown',{bubbles:true}));
                              for(const value of [...values,...[...values].reverse()]){
                                await new Promise(requestAnimationFrame);
                                const start=performance.now();el.value=String(value);
                                el.dispatchEvent(new Event('input',{bubbles:true}));
                                const ms=performance.now()-start;
                                out.push({value:Number(el.value),ms,...hotState()});
                              }
                              el.dispatchEvent(new PointerEvent('pointerup',{bubbles:true}));return out;
                            }""",{"key":key,"values":values})
                            for record in result:
                                assert record["joint"]==enabled and (record["tier"] is not None)==enabled,(enabled,atm,record)
                                measurements.append(dict(enabled=enabled,atmosphere=atm,control=key,**record))
                            expect(page.locator("#export-button")).to_be_enabled(timeout=30000)
                            page.locator("#number-"+key).evaluate("(el,v)=>{el.value=v;el.dispatchEvent(new Event('change',{bubbles:true}));}",center)
                            expect(page.locator("#export-button")).to_be_enabled(timeout=30000)
                    if enabled:
                        kernel.refuse=True
                        el=page.locator("#range-inclination");el.dispatch_event("pointerdown")
                        el.evaluate("el=>{el.value='75.3';el.dispatchEvent(new Event('input',{bubbles:true}));}")
                        assert page.evaluate("hotState().joint")
                        el.dispatch_event("pointerup")
                        expect(page.locator("#model-status-text")).to_contain_text("atmosphere table")
                        expect(page.locator("#export-button")).to_be_disabled()
                        assert page.evaluate("hotState().tier") is None
                        kernel.refuse=False
                    for name in ("weights","policy"):
                        assert sum("/joint/"+name+".json.gz" in url for url in requests)==int(enabled)
                    assert not errors,errors
                    page.close()
                browser.close()
        finally:
            server.shutdown();server.server_close()
    write(OUT/"real-sliders.json",measurements)
    print("Measured",len(measurements),"real drag events and verified native refusal propagation.")

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("panels","sliders"))
    if p.parse_args().stage=="panels":panels()
    else:sliders()

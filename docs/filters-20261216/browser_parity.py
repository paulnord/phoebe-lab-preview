"""Check accepted and refused combinations against the production browser and the frozen native test."""
import json,sys,os
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright
from colab_ui_bridge_browser import ROOT,launcher,ProbeKernel
base=ROOT/'site/experiment/classic-multiband'
manifest=json.loads((base/'manifest.json').read_text())
experiment=Path(sys.argv[1]).resolve()
source = (ROOT / "site/assets/app.js").read_text().split("const nativeFiles=bindNativeFiles(")[0]
source += (experiment / "classic-harness.js").read_text().split("globalThis.classicBatch =")[0]
source += """
const runtime = await import('../experiment/classic-multiband/load.mjs').then(m => m.openRuntime());
const mb = await import('../experiment/classic-multiband/predict.mjs');
globalThis.batch = async ({group,band,method,rows}) => {
  const spec = await runtime.load(group,band,method);
  return rows.map(p=>{
    const result=mb.predict(spec,p,controls=>classicView(controls,syntheticV,true));
    if (!result) return null;
    if (result.phases.length!==513 || result.model[0]!==result.model[512] ||
        result.phases.some((v,i)=>v!==i/512-.5)) throw Error('Incorrect grid or endpoint');
    return result.model.slice(0,512);
  });
};
"""


def check(page):
    results=[]
    bands=json.loads(Path('parity/bands.json').read_text())
    for fam in ['detached','contact','semi_primary','semi_secondary','blackbody','tmap_sdO']:
        params=json.loads(Path('parity',fam+'.json').read_text())
        with np.load('parity/'+fam+'.npz') as expected:
            for b,band in enumerate(bands,1):
                for method in ['direct','corrected']:
                    on=method in manifest['validated'][band][fam]
                    args=dict(group=fam,band=band,method=method,rows=params if on else [])
                    row=dict(family=fam,band=band,method=method,enabled=on,systems=len(params) if on else 0)
                    if not on:
                        message=page.evaluate("""args=>batch(args).then(()=>'unexpectedly enabled',e=>e.message)""",args)
                        assert message.startswith('Preview method unavailable'),(row,message)
                        results.append(row)
                        continue
                    out=page.evaluate('args=>batch(args)',args)
                    delta=[]
                    for i,(actual,truth) in enumerate(zip(out,expected[method+str(b)],strict=True)):
                        ok=bool(np.isfinite(truth).all() and truth.min()>0)
                        assert (actual is not None)==ok,(row,i,ok,expected['ids'][i])
                        if ok:
                            error=float(np.abs(actual-truth).max())
                            assert error<1.e-8,(row,i,error,expected['ids'][i])
                            delta.append(error)
                    results.append(dict(**row,returned=len(delta),max_absolute_error=max(delta)))
        print(fam,'validated',len(results),'methods checked',flush=True)
    Path('scores/browser-parity.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__ == "__main__":
    hashes = json.loads((ROOT / "site/experiment/hot-wide/validation.json").read_text())["table_sha256"]
    os.environ["PHOEBE_HOT_PASSBAND_METADATA"] = json.dumps({k: {"sha256": v} for k, v in hashes.items()})
    server = launcher.start_lab(ROOT / "site", kernel=ProbeKernel(), joint_hot=True)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"), args=["--no-sandbox"])
            page = browser.new_page()
            page.on("pageerror", lambda err: print(err, flush=True))
            page.route("**/assets/app.js*", lambda r: r.fulfill(body=source, content_type="text/javascript"))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.wait_for_function("!!globalThis.batch && globalThis.classicReady?.()")
            check(page)
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

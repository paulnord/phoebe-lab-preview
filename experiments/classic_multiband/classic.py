"""Run the pinned Classic selector on physical controls. No PHOEBE or observations required."""
import contextlib
import os
import subprocess
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from common import *


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextlib.contextmanager
def classic_session():
    from playwright.sync_api import sync_playwright
    tree = subprocess.check_output(["git", "-C", REPO, "rev-parse", f"{CLASSIC_REV}:site"], text=True).strip()
    assert tree == read(INPUTS/"pins.json")["classic_site_tree"]
    # The published review branch inherits the entire original site verbatim.
    subprocess.run(["git","-C",REPO,"diff","--quiet",CLASSIC_REV,"--","site"], check=True)
    site = REPO / "site"
    source = (site/"assets/app.js").read_text()
    signature = "function compareDisplayCurve(curve, obs, matchObservations=true)"
    assert source.count(signature) == 1
    # Disable data-dependent display scaling; otherwise empty observations give a 0/0 scale.
    source = source.replace(signature, signature.replace("=true", "=false"))
    source = source.split("const nativeFiles=bindNativeFiles(")[0] + (HERE/"classic-harness.js").read_text()
    hashes = read(site/"experiment/hot-wide/validation.json")["table_sha256"]
    config = dict(table_sha256=hashes, jointHot=True, previewModels=True)
    server = ThreadingHTTPServer(("127.0.0.1",0), partial(Quiet,directory=str(site)))
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}/"
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"), headless=True,
                                          args=["--no-sandbox","--disable-gpu"])
            page = browser.new_page()
            errors = []
            page.on("pageerror",lambda error: errors.append(str(error)))
            def route(req):
                url = req.request.url
                if not url.startswith(origin) or "/_phoebe_native/" in url:
                    req.abort()
                elif "/assets/app.js" in url:
                    req.fulfill(body=source,content_type="text/javascript")
                else:
                    req.continue_()
            page.route("**/*",route)
            page.add_init_script("globalThis.Worker=class {constructor(){throw Error('unexpected worker')}};" +
                                 "globalThis.PHOEBE_COLAB_NATIVE="+json.dumps(config)+";")
            page.goto(origin)
            try:
                page.wait_for_function("globalThis.classicReady?.()",timeout=35000)
            except Exception as exc:
                raise RuntimeError(f"Classic assets failed to initialize: {errors}") from exc
            def predict(parameters):
                out = []
                for i in range(0,len(parameters),32):
                    records = page.evaluate("args => classicBatch(args)",parameters[i:i+32])
                    for rec in records:
                        if "flux" in rec:
                            x = np.asarray(rec.pop("phase"))
                            y = np.interp((GRID-x[0])%1+x[0],x,rec.pop("flux"))
                            rec["v"] = y / np.median(y)
                        else:
                            rec["v"] = np.full(len(GRID), np.nan)
                        out.append(rec)
                if errors:
                    raise RuntimeError(errors)
                return out
            yield predict
            browser.close()
    finally:
        server.shutdown()
        server.server_close()

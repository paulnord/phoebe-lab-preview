"""Check first-use passband progress and late preview fingerprints through HTTP."""
import os
from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ProbeKernel, ROOT, launcher


class LazyProbe(ProbeKernel):
    hot = None

    def passband_metadata(self):
        return {"passbands":self.hot or {}, "blackbody_table_sha256":{}}

    def stream(self, job_id, operation, payload):
        if payload["parameters"].get("hot_atmosphere") == "tmap_sdO":
            yield {"type":"progress", "stage":"Downloading TMAP atmosphere tables…"}
            self.hot = {name:{"timestamp":"test date", "sha256":char*64}
                        for name,char in [("Johnson:V","d"),("Bolometric:900-40000","e")]}
            yield {"type":"progress", "stage":"TMAP tables ready", **self.passband_metadata()}
        yield from super().stream(job_id,operation,payload)


def main():
    kernel = LazyProbe()
    server = launcher.start_lab(ROOT / "site", kernel=kernel)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"),
                                        args=["--no-sandbox","--disable-dev-shm-usage"])
            page = browser.new_page(viewport={"width":1280,"height":900})
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
            assert kernel.hot is None
            assert page.evaluate("Object.keys(PHOEBE_COLAB_NATIVE.table_sha256).length") == 0
            page.locator("#example-choice").select_option("examples/observed-m31.json")
            page.locator("#example-button").click()
            expect(page.locator("#dataset-name")).to_contain_text("Johnson V model proxy")
            expect(page.locator("#hot-tmap-table-info")).to_contain_text("eeeeeeeeeeee",timeout=15000)
            expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
            assert page.evaluate("PHOEBE_COLAB_NATIVE.table_sha256['Johnson:V']") == "d"*64
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print("Ordinary startup and late TMAP metadata updates passed through the Colab bridge.")


if __name__ == "__main__":
    main()

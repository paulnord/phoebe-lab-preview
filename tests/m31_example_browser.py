"""The observed M 3-1 example retains its radii and labels its V-band proxy."""
import os
from playwright.sync_api import expect, sync_playwright

from colab_ui_bridge_browser import ProbeKernel, ROOT, launcher


class M31Probe(ProbeKernel):
    def stream(self, job_id, operation, payload):
        if payload["dataset"].get("atlas_id") == "m31":
            data = payload["dataset"]
            params = payload["parameters"]
            assert data["model_passband_proxy"] and data["native_passband"] == "Johnson:V"
            assert len(data["x"]) == len(data["sigma"]) == 171
            rows = data["radial_velocity"]["rows"]
            assert len(rows) == 12 and all(row[2] is None and row[4] is None for row in rows)
            assert .411 < params["radius_primary"] < .413 and .230 < params["radius_secondary"] < .232
            assert not params["semidetached"] and not params["contact"]
        yield from super().stream(job_id, operation, payload)


def main():
    server = launcher.start_lab(ROOT / "site", kernel=M31Probe())
    url = f"http://127.0.0.1:{server.server_port}/?example=observed-m31"
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"),
                                         args=["--no-sandbox","--disable-dev-shm-usage"])
            page = browser.new_page(viewport={"width":1280,"height":900})
            errors=[]
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(url)
            expect(page.locator("#dataset-name")).to_contain_text("Johnson V model proxy")
            expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
            expect(page.locator("#rv-summary")).to_contain_text("12 measured velocities")
            assert page.locator("#range-radius_primary").get_attribute("max") == "0.45"
            page.get_by_role("button",name="Print report",exact=True).click()
            expect(page.locator("#print-report-content")).to_contain_text("not a matched-band fit")
            page.get_by_role("button",name="Close print report").click()
            page.locator("#effects summary").click()
            page.locator("#hot-atmosphere").select_option("blackbody")
            expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print("M 3-1 example, true RV channel, proxy label and both atmospheres passed.")


if __name__ == "__main__":
    main()

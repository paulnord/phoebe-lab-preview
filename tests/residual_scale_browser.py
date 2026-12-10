"""The linear residual scale does not chase previews or completed improvements."""
import os
import math
from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ProbeKernel, ROOT, launcher


class ResidualProbe(ProbeKernel):
    @staticmethod
    def result(payload, fit=False):
        out = ProbeKernel.result(payload, fit)
        inclination = payload["parameters"]["inclination"]
        magnitude = .01 if inclination == 80 else .20 if inclination == 85 else .08
        c = out["comparison"]
        c["residual"] = [magnitude * (-1)**i for i in range(len(c["flux"]))]
        c["model_at_data"] = [value - delta for value, delta in zip(c["flux"], c["residual"])]
        c["rms"] = magnitude
        return out


def main():
    kernel = ResidualProbe()
    server = launcher.start_lab(ROOT / "site", kernel=kernel)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"),
                                        args=["--no-sandbox", "--disable-dev-shm-usage"])
            page = browser.new_page(viewport={"width":1280,"height":850})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            export = page.locator("#export-button")
            rescale = page.get_by_role("button", name="Rescale residuals")
            residual = page.locator("#residual-curve")
            def maximum():
                return residual.evaluate("canvas => canvas.chart.max")
            def set_inclination(value):
                control = page.locator("#number-inclination")
                control.fill(str(value))
                control.press("Tab")
                expect(export).to_be_enabled(timeout=15000)
            expect(export).to_be_enabled(timeout=15000)
            initial = maximum()
            assert math.isclose(initial, .096)
            set_inclination(80)
            expect(page.locator("#rms-stat")).to_have_text("0.0100")
            assert maximum() == initial, "an improved model silently changed the scale"
            before = len(kernel.calls)
            rescale.click()
            assert math.isclose(maximum(), .012)
            assert len(kernel.calls) == before
            set_inclination(85)
            expect(page.locator("#rms-stat")).to_have_text("0.2000")
            assert math.isclose(maximum(), .012)
            expect(page.locator("#residual-overflow")).to_contain_text("180 outside scale")
            page.get_by_role("button", name="Print report", exact=True).click()
            expect(page.locator(".report-residual-curve")).to_contain_text("fixed ±0.012")
            expect(page.locator(".report-residual-curve")).to_contain_text("180 outside scale")
            page.get_by_role("button", name="Close print report").click()
            page.locator("#plot-settings summary").click()
            page.locator("#show-signedLog").check()
            expect(rescale).to_be_hidden()
            expect(page.locator("#residual-overflow")).to_be_hidden()
            assert maximum() > .012
            page.locator("#show-signedLog").uncheck()
            assert math.isclose(maximum(), .012)
            rescale.click()
            assert math.isclose(maximum(), .24)
            expect(page.locator("#residual-overflow")).to_be_hidden()
            page.locator("#example-choice").select_option("examples/kepler-4544587-time.json")
            page.locator("#example-button").click()
            expect(page.locator("#time-curve")).to_be_visible()
            expect(export).to_be_enabled(timeout=15000)
            assert math.isclose(maximum(), .096), "new dataset retained old scale"
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print("Linear residual scale, clipping, printing, signed-log, and dataset reset PASS.")


if __name__ == "__main__":
    main()

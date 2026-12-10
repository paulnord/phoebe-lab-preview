"""Fine-button and one-key nudge checks in the Colab workbench."""
import math
import os
from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ProbeKernel, ROOT, launcher

STEPS = dict(period=1e-7, epoch=1e-7, inclination=.01, eccentricity=.0001, omega=.1,
             radius_primary=.0001, radius_secondary=.0001, fillout_factor=.0001,
             primary_mass=.001, mass_ratio=.001, primary_teff=10, temperature_ratio=.0001)


def main():
    kernel = ProbeKernel()
    server = launcher.start_lab(ROOT / "site", kernel=kernel)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"),
                                        args=["--no-sandbox", "--disable-dev-shm-usage"])
            page = browser.new_page(viewport={"width": 1440, "height": 840})
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(f"http://127.0.0.1:{server.server_port}/?example=observed-m31")
            expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
            assert page.locator("#parameter-controls input[type=range]").count() == len(STEPS)
            assert page.locator(".slider-fine").count() == len(STEPS)

            def check(key, nudge=True):
                number = page.locator(f"#number-{key}")
                slider = page.locator(f"#range-{key}")
                fine = page.locator(f"#{key}-fine")
                original = float(number.input_value())
                count = len(kernel.calls)
                if fine.get_attribute("aria-pressed") == "true":
                    fine.click()
                expect(fine).to_have_attribute("aria-pressed", "false")
                fine.click()
                expect(fine).to_have_attribute("aria-pressed", "true")
                expect(slider).to_have_value("0")
                assert float(number.input_value()) == original, key
                assert len(kernel.calls) == count, "a view-only change submitted a job"
                if nudge:
                    slider.press("ArrowRight")
                    changed = float(number.input_value())
                    assert math.isclose(changed, original + STEPS[key], abs_tol=1e-10, rel_tol=0), (key, original, changed)
                    expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
                fine.click()
                expect(fine).to_have_attribute("aria-pressed", "false")
                assert float(number.input_value()) == (changed if nudge else original)

            for key in STEPS:
                if key != "fillout_factor":
                    check(key)
            def load(value):
                page.locator("#example-choice").select_option(value)
                page.locator("#example-button").click()
            load("examples/observed-v693-cas-tess.json")
            expect(page.locator("#fillout_factor-fine")).to_be_visible()
            expect(page.locator("#radius_primary-fine")).to_be_hidden()
            expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
            check("fillout_factor")
            load("observed-sz-her")
            expect(page.locator("#radius_secondary-fine")).to_be_hidden()
            expect(page.locator("#radius_primary-fine")).to_be_visible()
            check("radius_primary", nudge=False)
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print("All 12 model sliders support Fine; nudges, hot radii, and geometry-dependent controls pass.")


if __name__ == "__main__":
    main()

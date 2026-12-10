"""Exercise independent panes, both viewport layouts, and reports with the Colab transport probe."""
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ProbeKernel, ROOT, launcher


def main():
    kernel = ProbeKernel()
    server = launcher.start_lab(ROOT / "site", kernel=kernel)
    url = f"http://127.0.0.1:{server.server_port}/?example=observed-m31"
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(
                executable_path=os.environ.get("PHOEBE_CHROMIUM"),
                args=["--no-sandbox", "--disable-dev-shm-usage"],
            )
            page = browser.new_page(viewport={"width": 1320, "height": 615}, reduced_motion="reduce")
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.add_init_script("""const arc = CanvasRenderingContext2D.prototype.arc;
              CanvasRenderingContext2D.prototype.arc = function(x, ...args) {
                if (this.canvas.id === 'orbit-curve' && this.fillStyle === '#97571a') {
                  window.orbitMarker = (x - 42) / (this.canvas.clientWidth - 13 - 42);
                }
                return arc.call(this, x, ...args);
              };""")
            page.goto(url)
            expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
            plot = page.locator("#workbench-plots")
            controls = page.locator("#workbench-controls")
            results = page.locator("#workbench-results")
            mass = page.locator("#range-primary_mass")
            expect(page.locator("#dataset-name")).to_contain_text("Johnson V model proxy")
            rv = plot.locator("#rv-title")
            expect(rv).to_be_visible()
            expect(plot.locator("#residual-title")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            assert all(p.evaluate("e=>getComputedStyle(e).overflowY") == "auto"
                       for p in [controls, plot, results])
            mass.scroll_into_view_if_needed()
            original_y = mass.bounding_box()["y"]
            rv.scroll_into_view_if_needed()
            assert plot.evaluate("e=>e.scrollTop") > 0
            assert mass.bounding_box()["y"] == original_y
            results.evaluate("e=>e.scrollTop=e.scrollHeight")
            assert results.evaluate("e=>e.scrollTop") > 0
            assert mass.bounding_box()["y"] == original_y
            plot.evaluate("e=>e.scrollTop=0")
            divider = page.get_by_role("separator", name="Resize model controls")
            initial = controls.bounding_box()["width"]
            divider.focus()
            divider.press("ArrowRight")
            assert controls.bounding_box()["width"] == initial + 16
            box = divider.bounding_box()
            page.mouse.move(box["x"] + 4, box["y"] + 80)
            page.mouse.down()
            page.mouse.move(box["x"] - 30, box["y"] + 80)
            page.mouse.up()
            assert controls.bounding_box()["width"] < initial
            divider.dblclick()
            assert controls.bounding_box()["width"] == initial
            orbit = page.get_by_role("button", name="View stars & orbit")
            orbit.click()
            expect(page.locator("#orbit-dialog")).to_be_visible()
            page.locator("#orbit-view").select_option("above")
            phase = page.locator("#orbit-phase")
            def check_phase(value, position):
                phase.fill(str(value))
                assert abs(page.evaluate("window.orbitMarker") - position) < 1e-8
                assert abs(phase.evaluate("el=>parseFloat(el.style.getPropertyValue('--fill'))") / 100 - position) < 1e-8
            assert (float(phase.get_attribute("min")), float(phase.get_attribute("max"))) == (-.25, .75)
            main_zero = page.locator("#light-curve").evaluate("c=>(c.chart.phaseX(0)-c.chart.L)/(c.chart.w-c.chart.L-c.chart.R)")
            assert main_zero == .25
            check_phase(0, main_zero)
            check_phase(.25, .50)
            expect(page.locator("#orbit-time")).to_contain_text("0.250")
            check_phase(.75, 1)
            endpoint = page.locator("#orbit-sky").evaluate("c=>c.toDataURL()")
            check_phase(-.25, 0)
            assert page.locator("#orbit-sky").evaluate("c=>c.toDataURL()") == endpoint
            check_phase(.625, .875)
            sky = page.locator("#orbit-sky").evaluate("c=>c.toDataURL()")
            page.locator("#orbit-close").click()
            expect(orbit).to_be_focused()
            page.locator("#plot-settings summary").click()
            page.locator("#show-shiftedPhase").uncheck()
            orbit.click()
            assert (float(phase.get_attribute("min")), float(phase.get_attribute("max"))) == (-.5, .5)
            expect(page.locator("#orbit-time")).to_contain_text("−0.375")
            assert abs(page.evaluate("window.orbitMarker") - .125) < 1e-8
            assert page.locator("#orbit-sky").evaluate("c=>c.toDataURL()") == sky, "changing display shifted the stars"
            main_zero = page.locator("#light-curve").evaluate("c=>(c.chart.phaseX(0)-c.chart.L)/(c.chart.w-c.chart.L-c.chart.R)")
            assert main_zero == .5
            check_phase(0, main_zero)
            page.locator("#orbit-close").click()
            expect(orbit).to_be_focused()
            if os.environ.get("PHOEBE_LAYOUT_SCREENSHOTS"):
                rv.scroll_into_view_if_needed()
                page.screenshot(path=str(Path(os.environ["PHOEBE_LAYOUT_SCREENSHOTS"]) / "desktop.png"))
            before = list(kernel.calls)
            value = mass.input_value()
            for width in (850, 390):
                page.set_viewport_size({"width": width, "height": 750})
                page.get_by_role("button", name="Controls", exact=True).click()
                expect(mass).to_be_visible()
                assert mass.input_value() == value
                expect(plot).to_be_hidden()
                page.get_by_role("button", name="Results", exact=True).click()
                expect(page.locator("#orbit-summary")).to_be_visible()
                expect(page.locator("#export-button")).to_be_enabled()
                expect(controls).to_be_hidden()
                page.get_by_role("button", name="View stars & orbit").click()
                expect(page.locator("#orbit-dialog")).to_be_visible()
                page.locator("#orbit-close").click()
                page.get_by_role("button", name="Print report", exact=True).click()
                expect(page.locator("#print-report-content figure.report-plot")).to_have_count(4)
                page.get_by_role("button", name="Close print report").click()
                expect(results).to_be_visible()
                expect(plot).to_be_hidden()
                page.get_by_role("button", name="Plots", exact=True).click()
                expect(page.locator("#light-curve")).to_be_visible()
                assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            if os.environ.get("PHOEBE_LAYOUT_SCREENSHOTS"):
                page.screenshot(path=str(Path(os.environ["PHOEBE_LAYOUT_SCREENSHOTS"]) / "narrow.png"))
            assert kernel.calls == before, "navigation or printing started a model calculation"
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print("Independent scrolling, resize, orbit access, mobile tabs and full report PASS.")


if __name__ == "__main__":
    main()

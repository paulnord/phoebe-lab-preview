"""Exercise the printable snapshot through the Colab native HTTP bridge."""
import os
import subprocess
from pathlib import Path
import tempfile
import threading

from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ProbeKernel, ROOT, launcher


class PausedProbe(ProbeKernel):
    hold = threading.Event()
    hold.set()

    def stream(self, *args):
        self.hold.wait(20)
        yield from super().stream(*args)


def main():
    kernel = PausedProbe()
    server = launcher.start_lab(ROOT / "site", kernel=kernel)
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    try:
        with sync_playwright() as pw:
            args = {"args": ["--no-sandbox", "--disable-dev-shm-usage"]}
            if os.environ.get("PHOEBE_CHROMIUM"):
                args["executable_path"] = os.environ["PHOEBE_CHROMIUM"]
            browser = pw.chromium.launch(**args)
            page = browser.new_page(viewport={"width": 1280, "height": 900}, accept_downloads=True)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.add_init_script("""window.print = () => {
                const copy = document.querySelector('#phoebe-print-copy');
                window.printed = [!!copy, copy?.querySelectorAll('img').length,
                    document.body.classList.contains('phoebe-printing')];
            };""")
            page.goto(url)
            expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
            summary = page.locator("#orbit-summary")
            expect(summary).to_contain_text("Relative semimajor axis")
            expect(summary).to_contain_text("displayed RVs do not set the scale")
            expect(summary).to_contain_text("Primary radius")
            groups = page.locator("#parameter-controls > section")
            assert groups.locator("h3").all_text_contents() == [
                "Orbit & timing", "Size & shape", "Mass & temperature"]
            def widths(width):
                page.set_viewport_size({"width": width, "height": 780})
                page.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), width
                if width <= 1100:
                    page.locator('[data-workbench-view="controls"]').click()
                    xs = [group.bounding_box()["x"] for group in groups.all()]
                    page.locator('[data-workbench-view="plots"]').click()
                else:
                    xs = [group.bounding_box()["x"] for group in groups.all()]
                return page.locator("#light-curve").bounding_box()["width"], xs
            narrow, desktop_columns = widths(1280)
            wide, _ = widths(1550)
            assert wide > narrow and len(set(desktop_columns)) == 3
            assert len(set(widths(850)[1])) == 2
            assert len(set(widths(400)[1])) == 1
            widths(1280)
            live_values = summary.locator("dd").all_text_contents()
            calls = list(kernel.calls)
            def plot_images():
                return page.locator("#light-curve, #residual-curve, #rv-curve").evaluate_all(
                    "(cs) => cs.map(c => c.toDataURL())")
            settings = page.locator("#plot-settings")
            settings.locator("summary").click()
            shifted = page.locator("#show-shiftedPhase")
            expect(shifted).to_be_checked()
            moved = plot_images()
            for plot_id in ("#light-curve","#residual-curve"):
                assert page.locator(plot_id).evaluate(
                    "c => (c.chart.phaseX(0)-c.chart.L)/(c.chart.w-c.chart.L-c.chart.R)") == .25
            shifted.uncheck()
            original = plot_images()
            assert all(a!=b for a,b in zip(original,moved))
            assert page.locator("#light-curve").evaluate("c => c.chart.start")==-.5
            assert page.evaluate("JSON.parse(localStorage.getItem('phoebe.plot.settings')).shiftedPhase") is False
            shifted.check()
            assert plot_images()==moved
            assert settings.get_attribute("open") is not None, "inside click closed Plot settings"
            page.locator("#curve-title").click()
            assert settings.get_attribute("open") is None, "outside click did not dismiss Plot settings"
            settings.locator("summary").click()
            assert settings.get_attribute("open") is not None
            expect(page.locator("#export-button")).to_be_enabled()
            assert kernel.calls==calls, "phase window requested a calculation"

            page.get_by_role("button", name="Print report", exact=True).click()
            assert settings.get_attribute("open") is None, "Print report click did not dismiss Plot settings"
            report = page.locator("#print-report-content")
            expect(report).to_contain_text("Current completed native PHOEBE result")
            expect(report).to_contain_text("Residual RMS: 0.0000")
            expect(report).to_contain_text("Radial velocities")
            expect(report).to_contain_text("Current model settings")
            expect(report).to_contain_text("Orbit & stars")
            expect(report).to_contain_text("Orbital phase −0.25 to +0.75")
            chart_images=report.locator(".report-page--charts .report-plot img")
            assert chart_images.evaluate_all("imgs => imgs.map(i => [i.naturalWidth,i.naturalHeight])")==[
                [1520,792],[1520,232],[1520,424]]
            axis_pixels=chart_images.evaluate_all("""imgs => imgs.map(img => {
                const c=document.createElement('canvas');
                c.width=img.naturalWidth;c.height=img.naturalHeight;
                const ctx=c.getContext('2d');ctx.drawImage(img,0,0);
                const rgba=ctx.getImageData(0,0,c.width,c.height).data;
                return [98,445,791,1138,1484].map(x=>{
                    let count=0;
                    for(let y=42;y<c.height-53;y++){
                        let v=(y*c.width+x)*4;
                        if(rgba[v+3]>90 && Math.abs(rgba[v]-175)<5 &&
                           Math.abs(rgba[v+1]-172)<5 && Math.abs(rgba[v+2]-182)<5)count++;
                    }
                    return count;
                });
            })""")
            assert all(min(ticks)>10 for ticks in axis_pixels), axis_pixels
            assert plot_images()==moved, "printing mutated the live graphs"

            derived = report.locator("table").first.locator("tbody tr td:nth-child(2)")
            assert derived.all_text_contents() == live_values
            expect(report).to_contain_text("Standard (CK2004)")
            view_images = report.locator(".report-perspectives img")
            expect(view_images).to_have_count(2)
            assert view_images.nth(0).get_attribute("src") != view_images.nth(1).get_attribute("src")
            assert view_images.nth(1).evaluate("""img => {
                const c=document.createElement('canvas');
                c.width=img.naturalWidth; c.height=img.naturalHeight;
                const ctx=c.getContext('2d');
                ctx.drawImage(img,0,0);
                const pixels=ctx.getImageData(0,0,c.width,c.height).data;
                for(let i=0;i<pixels.length;i+=4){
                    if(pixels[i]===73 && pixels[i+1]===54 && pixels[i+2]===121 && pixels[i+3]===255)return true;
                }
                return false;
            }"""), "printed overhead orbit lost its dark opaque dash"

            expect(report).to_contain_text("Earth view")
            expect(report).to_contain_text("View from above")
            assert report.locator("img").count() >= 5
            assert all(url.startswith("data:image/png;base64,") for url in
                       report.locator("img").evaluate_all("(imgs) => imgs.map(i => i.src)"))
            page.get_by_role("button", name="Print / Save as PDF").click()
            page.wait_for_function("Array.isArray(window.printed)")
            assert page.evaluate("window.printed") == [True, report.locator("img").count(), True]
            page.emulate_media(media="print")
            expect(page.locator("#phoebe-print-copy")).to_be_visible()
            expect(page.locator(".workspace")).not_to_be_visible()
            print_images=page.locator("#phoebe-print-copy .report-page--charts .report-plot img")
            rects=print_images.evaluate_all("imgs => imgs.map(i => [i.getBoundingClientRect().x,i.getBoundingClientRect().width,i.getBoundingClientRect().height])")
            assert len({(x,w) for x,w,h in rects})==1, rects
            for rect, mm in zip(rects,(99,29,53)):
                assert abs(rect[2]*25.4/96-mm)<.03, rects

            with tempfile.TemporaryDirectory() as td:
                for paper in ("Letter","A4"):
                    if paper!="Letter":
                        page.emulate_media(media="screen")
                        page.evaluate("window.printed = null")
                        page.get_by_role("button", name="Print / Save as PDF").click()
                        page.wait_for_function("Array.isArray(window.printed)")
                        page.emulate_media(media="print")
                        expect(page.locator("#phoebe-print-copy")).to_be_visible()
                    pdf=Path(td)/f"{paper}.pdf"
                    assert len(page.pdf(path=str(pdf),format=paper))>5000
                    target=os.environ.get("PHOEBE_TEST_PDF_DIR")
                    if target:
                        (Path(target)/pdf.name).write_bytes(pdf.read_bytes())
                    pages=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True).split("\f")
                    assert len(pages)==3 and not pages[2].strip(), [p[:120] for p in pages]
                    assert all(title in pages[0] for title in ("Light curve","Residuals","Radial velocities"))
                    assert all(title in pages[1] for title in ("Orbit perspectives","Current model settings","Computation and fit")), pages[1]
                page.emulate_media(media="screen")
                with page.expect_download() as info:
                    page.get_by_role("button", name="Download report (HTML)").click()
                path = Path(td) / info.value.suggested_filename
                info.value.save_as(path)
                saved = path.read_text()
                assert "Current model settings" in saved and "data:image/png;base64," in saved
                assert "<script" not in saved and "Download report (HTML)" not in saved
            assert kernel.calls == calls, "printing submitted a compute or fit job"
            page.get_by_role("button", name="Close print report").click()
            expect(page.locator("#phoebe-print-copy")).to_have_count(0)
            page.locator("#example-choice").select_option("examples/kepler-4544587-time.json")
            page.locator("#example-button").click()
            expect(page.locator("#time-curve")).to_be_visible()
            expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
            page.get_by_role("button", name="Print report", exact=True).click()
            expect(report).to_contain_text("Unfolded observations")
            page.evaluate("window.printed = null")
            page.get_by_role("button", name="Print / Save as PDF").click()
            page.wait_for_function("Array.isArray(window.printed)")
            page.emulate_media(media="print")
            expect(page.locator("#phoebe-print-copy")).to_be_visible()
            with tempfile.TemporaryDirectory() as td:
                pdf=Path(td)/"unfolded.pdf"
                page.pdf(path=str(pdf),format="Letter")
                target=os.environ.get("PHOEBE_TEST_PDF_DIR")
                if target:
                    (Path(target)/pdf.name).write_bytes(pdf.read_bytes())
                pages=subprocess.check_output(["pdftotext","-layout",str(pdf),"-"],text=True).split("\f")
                assert len(pages)==3 and not pages[-1].strip()
                assert all(title in pages[0] for title in ("Light curve","Residuals","Radial velocities"))
                assert "Unfolded observations" in pages[1] and "Orbit perspectives" in pages[1]
            page.emulate_media(media="screen")
            page.get_by_role("button", name="Close print report").click()
            kernel.hold.clear()
            page.get_by_role("button", name="Refined", exact=True).click()
            expect(page.locator("#export-button")).to_be_disabled()
            page.get_by_role("button", name="Print report", exact=True).click()
            expect(report).to_contain_text("no current exact PHOEBE result")
            expect(report).to_contain_text("No current exact fit statistics")
            expect(report).not_to_contain_text("Residual RMS: 0.0000")
            page.get_by_role("button", name="Close print report").click()
            mass=page.locator("#number-primary_mass")
            mass.fill("2.5")
            mass.dispatch_event("change")
            expect(summary.locator("dt").filter(has_text="Primary mass").locator("xpath=following-sibling::dd[1]")).to_have_text("2.5 M☉")
            expect(page.locator("#rv-mass-scale")).to_contain_text("2.5 M☉")

            kernel.hold.set()
            assert not errors, errors
            browser.close()
    finally:
        kernel.hold.set()
        server.shutdown()
        server.server_close()
    print("Printable snapshot, native bridge, PDF media, HTML download and stale-state checks passed.")


if __name__ == "__main__":
    main()

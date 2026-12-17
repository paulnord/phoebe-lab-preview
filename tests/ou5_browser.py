"""Exercise saved and edited Ou 5 examples through a running native Lab server."""

import json
import os
from pathlib import Path
import sys
from playwright.sync_api import expect, sync_playwright
from examples_picker_helpers import load_example


def test_ui(url):
    with sync_playwright() as driver:
        browser = driver.chromium.launch(
            executable_path=os.environ.get("PHOEBE_CHROMIUM"),
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        page = browser.new_page(viewport={"width": 1510, "height": 970})
        failures = []
        page.on("pageerror", lambda exc: failures.append(str(exc)))
        page.goto(url.rstrip("/") + "/?example=ou5-int-wfc-g")
        label = page.locator("#model-status-text")
        save = page.locator("#export-button")
        select = page.locator("#model-passband")
        legend = page.locator(".chart-legend span:last-child")
        try:
            for b, n, rms in [("g", 64, "0.02758"), ("r", 67, "0.01764"), ("i", 93, "0.02011")]:
                if b != "g":
                    load_example(page, f"examples/ou5-int-wfc-{b}.json")
                expect(label).to_contain_text("5,201 phases", timeout=30000)
                expect(page.locator("#dataset-description")).to_contain_text(f"{n} points")
                expect(page.locator("#chi-note")).to_contain_text(rms)
                expect(select).to_have_value("INTWFC:" + b)
                options = select.locator("option").evaluate_all("els=>els.map(o=>o.value).filter(Boolean)")
                assert len(options) == len(set(options)) == 23
                expect(page.locator("#preview-agreement")).to_be_visible(timeout=20000)
                expect(page.locator("#fit-button")).to_be_disabled()
                expect(page.locator("#multiband-controls")).to_be_hidden()
                expect(save).to_be_enabled()
                with page.expect_download() as download:
                    page.locator("#parameter-export-button").click()
                exported = json.loads(Path(download.value.path()).read_text())
                assert len(exported["observations"]["exposure_seconds"]) == n
                assert exported["computation"]["source"] == "ou5_reference"
                assert exported["computation"]["intensity_weighting"] == "photon"
                assert round(exported["statistics"]["weighted_rms_mag"], 5) == float(rms)
                with page.expect_download() as download:
                    save.click()
                csv = Path(download.value.path()).read_text().splitlines()
                assert len(csv) == 5202 and csv[1].endswith("INTWFC:" + b)
                print(b, n, label.inner_text(), rms, flush=True)
            slider = page.locator("#range-inclination")
            slider.dispatch_event("pointerdown")
            slider.evaluate("s=>{s.valueAsNumber=82.2;s.dispatchEvent(new Event('input',{bubbles:true}))}")
            expect(legend).to_contain_text("Native preview · INT/WFC i · 82.2°")
            expect(save).to_be_disabled()
            slider.dispatch_event("pointerup")
            expect(label).to_contain_text("Exact PHOEBE", timeout=90000)
            expect(label).to_contain_text("INTWFC:i")
            expect(save).to_be_enabled()
            # Keep the edited inclination and move a second control one step.
            radius = page.locator("#range-radius_secondary")
            radius.dispatch_event("pointerdown")
            radius.evaluate("e=>{e.stepDown(); e.dispatchEvent(new Event('input',{bubbles:true}))}")
            expect(legend).to_contain_text("Local preview · INT/WFC i")
            expect(legend).to_contain_text("timing uncertain")
            expect(save).to_be_disabled()
            expect(page.locator("#rms-stat")).to_have_text("—")
            radius.dispatch_event("pointerup")
            expect(save).to_be_enabled(timeout=180000)
            expect(label).to_contain_text("Exact PHOEBE")
            expect(page.locator("#preview-agreement")).to_be_visible()
            with page.expect_download() as download:
                page.locator("#parameter-export-button").click()
            edited = json.loads(Path(download.value.path()).read_text())
            assert edited["computation"]["source"] == "ou5_live"
            assert len(edited["observations"]["exposure_seconds"]) == 93
            page.locator("#reset-button").click()
            expect(label).to_contain_text("5,201 phases", timeout=30000)
            page.locator("#effects").evaluate("e=>e.open=true")
            select.select_option("2MASS:J")
            expect(legend).to_contain_text("Native preview · 2MASS J · 82.1° · shape only", timeout=20000)
            expect(page.locator("#passband-comparison")).to_contain_text("different filter")
            expect(page.locator("#fit-button")).to_be_disabled()
            expect(save).to_be_enabled(timeout=180000)
            with page.expect_download() as download:
                page.locator("#parameter-export-button").click()
            record = json.loads(Path(download.value.path()).read_text())
            assert record["observations"]["passband"] == "INTWFC:i"
            assert len(record["observations"]["exposure_seconds"]) == 93
            assert record["computation"]["source"] == "ou5_live"
            assert record["computation"]["intensity_weighting"] == "energy"
            assert record["computation"]["passband_sha256"] == json.loads(
                (Path(__file__).resolve().parents[1] / "site/experiment/ou5/manifest.json").read_text()
            )["bands"]["2MASS:J"]["table_sha256"]
            expect(page.locator("#fit-button")).to_be_disabled()
            load_example(page, "examples/hot-atlas-ou5-g.json")
            expect(select).to_have_value("SDSS:g")
            expect(page.locator("#passband-comparison")).to_contain_text("approximation")
            expect(label).to_contain_text("SDSS:g", timeout=90000)
            expect(save).to_be_enabled()
            expect(page.locator("#fit-button")).to_be_disabled()
            assert not failures, failures
            print("Live change, reset and mixed-table isolation passed.", flush=True)
        except Exception:
            print(
                "Status",
                label.inner_text(),
                page.locator("#dataset-description").inner_text(),
                failures,
            )
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    test_ui(sys.argv[1])

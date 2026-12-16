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
        try:
            for b, n, rms in [("g", 64, "0.02758"), ("r", 67, "0.01764"), ("i", 93, "0.02011")]:
                if b != "g":
                    load_example(page, f"examples/ou5-int-wfc-{b}.json")
                expect(label).to_contain_text("5,201 phases", timeout=30000)
                expect(page.locator("#dataset-description")).to_contain_text(f"{n} points")
                expect(page.locator("#chi-note")).to_contain_text(rms)
                expect(select).to_have_value("INTWFC:" + b)
                expect(page.locator("#fit-button")).to_be_disabled()
                expect(page.locator("#multiband-controls")).to_be_hidden()
                expect(save).to_be_enabled()
                with page.expect_download() as download:
                    page.locator("#parameter-export-button").click()
                exported = json.loads(Path(download.value.path()).read_text())
                assert len(exported["observations"]["exposure_seconds"]) == n
                assert exported["computation"]["source"] == "ou5_reference"
                assert round(exported["statistics"]["weighted_rms_mag"], 5) == float(rms)
                with page.expect_download() as download:
                    save.click()
                csv = Path(download.value.path()).read_text().splitlines()
                assert len(csv) == 5202 and csv[1].endswith("INTWFC:" + b)
                print(b, n, label.inner_text(), rms, flush=True)
            slider = page.locator("#range-inclination")
            slider.evaluate(
                """s=>{s.valueAsNumber=82.2;s.dispatchEvent(new Event('input',{bubbles:true}));s.dispatchEvent(new Event('change',{bubbles:true}))}"""
            )
            expect(label).to_contain_text("Exact PHOEBE", timeout=90000)
            expect(label).to_contain_text("INTWFC:i")
            expect(save).to_be_enabled()
            page.locator("#reset-button").click()
            expect(label).to_contain_text("5,201 phases", timeout=30000)
            load_example(page, "examples/hot-atlas-ou5-g.json")
            expect(save).to_be_disabled()
            expect(label).to_contain_text("observations only")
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

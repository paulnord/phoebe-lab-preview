"""Check the eight additional filters against a running native development notebook."""

import json
import os
from pathlib import Path
import sys
from playwright.sync_api import expect, sync_playwright
from examples_picker_helpers import load_example

ROOT = Path(__file__).resolve().parents[1]
RELEASE = json.loads((ROOT / "site/experiment/classic-multiband/manifest.json").read_text())
DATA = json.loads((ROOT / "site/examples/filter-comparison.json").read_text())


def check_filters(url):
    with sync_playwright() as driver:
        browser = driver.chromium.launch(
            executable_path=os.environ.get("PHOEBE_CHROMIUM"),
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        page = browser.new_page(viewport={"width": 1460, "height": 970})
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        status = page.locator("#model-status-text")
        select = page.locator("#model-passband")
        save = page.locator("#export-button")
        try:
            for index, band in enumerate(["Cousins:R", "SDSS:u", "SDSS:i", "SDSS:z", "2MASS:J", "2MASS:H", "2MASS:Ks", "INTWFC:i"]):
                label = band.replace(":", " ").replace("INTWFC", "INT/WFC")
                key = "filter-" + band.lower().replace(":", "-")
                if not index:
                    page.goto(url.rstrip("/") + "/?example=" + key)
                else:
                    load_example(page, key)
                expect(page.locator("#dataset-name")).to_have_text(
                    "Simulated binary · " + label, timeout=20000
                )
                expect(select).to_have_value(band)
                expect(save).to_be_enabled(timeout=155000)
                options = RELEASE["validated"][band]["detached"]
                method = page.locator("#multiband-method")
                assert set(method.evaluate("s=>[...s.options].filter(o=>!o.disabled).map(o=>o.value)")) == set(options)
                if options:
                    expect(method).to_have_value("corrected" if "corrected" in options else "direct")
                else:
                    expect(page.locator("#multiband-controls")).to_be_hidden()
                expect(page.locator("#fit-button")).to_be_enabled()
                expect(page.locator("#passband-comparison")).to_have_text(
                    f"Observed: {label} · Model: {label}"
                )
                with page.expect_download() as download:
                    save.click()
                csv = download.value.path().read_text().splitlines()
                assert len(csv) > 100 and all(row.endswith("," + band) for row in csv[1:])
                with page.expect_download() as download:
                    page.locator("#parameter-export-button").click()
                snapshot = json.loads(download.value.path().read_text())
                assert snapshot["authority"]["authoritative"]
                assert snapshot["observations"]["passband"] == band
                assert snapshot["computation"]["passband"] == band
                assert snapshot["computation"]["intensity_weighting"] == ("photon" if band == "INTWFC:i" else "energy")
                assert (
                    snapshot["computation"]["passband_sha256"]
                    == DATA["curves"][band]["table_sha256"]
                )
                print(
                    "Matched", band, status.inner_text(), "curve and parameter exports", flush=True
                )

                # A user file carrying the same band must open with the matching native model.
                raw = "phase,flux\n" + "\n".join(
                    f"{x},{y}" for x, y in zip(DATA["phase"], DATA["curves"][band]["flux"])
                )
                page.locator("#import-button").click()
                page.locator("#data-file").set_input_files(
                    dict(name=key + ".csv", mimeType="text/csv", buffer=raw.encode())
                )
                page.locator("#import-passband").select_option(band)
                page.locator("#load-file-button").click()
                expect(page.locator("#import-dialog")).to_be_hidden()
                expect(page.locator("#dataset-name")).to_have_text(key + ".csv")
                expect(select).to_have_value(band)
                expect(save).to_be_enabled(timeout=60000)
                expect(page.locator("#fit-button")).to_be_enabled()
                print("Imported", band, status.inner_text(), flush=True)
            page.locator("#effects summary").click()
            select.select_option("SDSS:r")
            expect(page.locator("#passband-comparison")).to_contain_text("different filter")
            expect(page.locator("#fit-button")).to_be_disabled()
            expect(page.locator("#multiband-controls")).to_be_visible()
            expect(save).to_be_enabled(timeout=155000)
            # Published observations are a separate import and display check.
            # Preserve the Cousins I identification, original HJD and differential magnitudes.
            observed = ROOT / "site/examples/observed-sz-her-cousins-i.csv"
            page.locator("#import-button").click()
            page.locator("#data-file").set_input_files(observed)
            page.locator("#import-passband").select_option("Cousins:I")
            page.locator("#x-kind").select_option("time")
            page.locator("#y-kind").select_option("magnitude")
            page.locator("#import-period").fill("0.8180837")
            page.locator("#import-epoch").fill("2454588.167997")
            page.locator("#load-file-button").click()
            expect(page.locator("#dataset-name")).to_have_text(observed.name)
            expect(select).to_have_value("Cousins:I")
            expect(save).to_be_enabled(timeout=155000)
            count = page.locator("#light-curve").evaluate("c=>c.chart.data.phase.length")
            assert count == len(observed.read_text().splitlines())-1 == 417
            print("SZ Her import verified", count, "Cousins I samples")
            assert not errors, errors
            print("Cross-filter fit disabled and SDSS r preview restored.", flush=True)
        except Exception:
            print(
                status.inner_text(), page.locator("#import-error").inner_text(), errors, flush=True
            )
            raise
        finally:
            browser.close()


if __name__ == "__main__":
    check_filters(sys.argv[1])

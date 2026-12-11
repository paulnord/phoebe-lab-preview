"""Exercise the grouped catalog, deferred load, and distinct model/data variants."""
import json
import os
from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ProbeKernel, ROOT, launcher
from examples_picker_helpers import load_example

GEOMETRY_DEMOS = {
    "examples/demo-semi-primary.json": ("semi", "primary", .75),
    "examples/demo-semi-secondary.json": ("semi", "secondary", .75),
    "examples/demo-contact.json": ("contact", "primary", .75),
    "examples/demo-contact-unequal.json": ("contact", "primary", .50),
}
BASE = set(GEOMETRY_DEMOS) | {
    "example.json", "examples/near-roche.json", "examples/grazing.json",
    "examples/deep-primary.json", "examples/eccentric.json", "examples/non-eclipsing.json",
    "examples/kepler-4544587.json", "examples/kepler-4544587-time.json", "kepler-tuned",
    "observed-sz-her", "observed-v1128-tau", "examples/observed-v2612-oph.json",
    "examples/observed-v693-cas-tess.json",
}
HOT = {row["path"] for row in json.loads((ROOT/"site/examples/hot-atlas.json").read_text())["examples"]
       if not row["path"].startswith("examples/hot-synthetic-")}
CALIBRATION = json.loads((ROOT/"site/examples/hot-preview-models.json").read_text())["models"][0]["table_sha256"]


class CatalogProbe(ProbeKernel):
    def __init__(self):
        super().__init__()
        self.inputs = []

    def stream(self, job_id, operation, payload):
        self.inputs.append(payload)
        yield from super().stream(job_id, operation, payload)


def main():
    old_manifest = os.environ.get("PHOEBE_HOT_PASSBAND_METADATA")
    os.environ["PHOEBE_HOT_PASSBAND_METADATA"] = json.dumps(
        {name: {"sha256": sha, "timestamp": "fixture"} for name, sha in CALIBRATION.items()})
    kernel = CatalogProbe()
    server = launcher.start_lab(ROOT / "site", kernel=kernel)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"),
                                        args=["--no-sandbox", "--disable-dev-shm-usage"])
            page = browser.new_page(viewport={"width": 1330, "height": 780})
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            export = page.locator("#export-button")
            expect(export).to_be_enabled(timeout=15000)
            launch = page.get_by_role("button", name="Examples", exact=True)
            launch.focus()
            launch.press("Enter")
            dialog = page.locator("#examples-dialog")
            expect(dialog).to_be_visible()
            keys = set(dialog.locator("input[type=radio]").evaluate_all("a=>a.map(x=>x.value)"))
            assert keys == BASE | HOT | {"examples/observed-g2837.json", "hot-g2837-preview"}, keys
            count = len(kernel.calls)
            dialog.get_by_text("Observed binaries", exact=True).click()
            dialog.get_by_text("Kepler · KIC 4544587", exact=True).click()
            dialog.get_by_text("Unfolded", exact=True).click()
            assert len(kernel.calls) == count
            expect(page.locator("#dataset-name")).to_have_text("Example binary")
            page.keyboard.press("Escape")
            expect(launch).to_be_focused()
            expect(dialog).to_be_hidden()
            for key, (geometry, donor, q) in GEOMETRY_DEMOS.items():
                load_example(page, key)
                selected_name = json.loads((ROOT / "site" / key).read_text())["name"]
                expect(page.locator("#dataset-name")).to_have_text(selected_name)
                expect(page.locator("#geometry-" + geometry)).to_be_checked()
                expect(export).to_be_enabled(timeout=15000)
                case = kernel.inputs[-1]
                assert case["dataset"]["synthetic"]
                assert case["dataset"]["native_passband"] == "Johnson:V"
                assert case["parameters"]["donor"] == donor
                assert case["parameters"]["mass_ratio"] == q
                assert case["dataset"]["provenance"]["truth"]["inclination"] != case["parameters"]["inclination"]
                expect(page.locator("#fit-button")).to_be_enabled()
            load_example(page, "kepler-tuned")
            expect(page.locator("#dataset-name")).to_contain_text("tuned, unfolded")
            expect(export).to_be_enabled(timeout=15000)
            assert kernel.inputs[-1]["parameters"]["irradiation"]
            load_example(page, "examples/observed-g2837.json")
            expect(page.locator("#dataset-name")).to_contain_text("G283.7")
            expect(export).to_be_enabled(timeout=15000)
            published = kernel.inputs[-1]["parameters"]
            load_example(page, "hot-g2837-preview")
            expect(page.locator("#dataset-description")).to_contain_text("separate local")
            expect(export).to_be_enabled(timeout=15000)
            assert kernel.inputs[-1]["parameters"] != published
            load_example(page, "examples/hot-atlas-ou5-g.json")
            expect(page.locator("#dataset-name")).to_contain_text("Ou 5")
            expect(export).to_be_disabled()
            count = len(kernel.calls)
            page.wait_for_timeout(200)
            assert len(kernel.calls) == count, "observations-only example triggered compute"
            # Archived light curves are displayed independently without invoking
            # a mismatched PHOEBE passband or populating fit results.
            for slug, name, count in (
                ("th315-ogle-i", "Th 3-15 · OGLE I", 396),
                ("th315-k2-11a", "Th 3-15 · K2 Campaign 11a", 1043),
                ("th315-k2-11b", "Th 3-15 · K2 Campaign 11b", 2012),
                ("phr1040-gaia-g", "PHR J1040−5417 · Gaia DR3 G", 46),
            ):
                calls = len(kernel.calls)
                load_example(page, "examples/observed-" + slug + ".json")
                expect(page.locator("#dataset-name")).to_have_text(name)
                expect(page.locator("#dataset-description")).to_contain_text(f"{count} points")
                expect(page.locator("#time-panel")).to_be_visible()
                expect(page.locator("#plot-placeholder")).to_be_hidden()
                expect(page.locator("#fit-button")).to_be_disabled()
                expect(export).to_be_disabled()
                chart = page.locator("#light-curve")
                assert chart.evaluate("c => c.chart.data.phase.length") == count
                saved = page.locator("#saved-starter-key")
                if "k2" in slug:
                    expect(saved).to_be_hidden()
                    assert not chart.evaluate("c => !!c.chart.starter")
                else:
                    band, samples = ("OGLE-IV:I", 201) if "ogle" in slug else ("GaiaDR3:G", 241)
                    expect(saved).to_contain_text(band)
                    expect(saved).to_be_visible()
                    assert chart.evaluate("c => c.chart.starter.model.length") == samples
                    assert chart.evaluate("c => c.chart.starter.model.every(y=>Number.isFinite(y)&&y>0)")
                    assert not page.locator("#residual-curve").evaluate("c => !!c.chart.starter")
                    page.locator("#plot-settings summary").click()
                    page.locator("#show-savedStarter").uncheck()
                    expect(saved).to_be_hidden()
                    assert not chart.evaluate("c => !!c.chart.starter")
                    page.locator("#show-savedStarter").check()
                    expect(saved).to_be_visible()
                    page.locator("#plot-settings summary").click()
                assert len(kernel.calls) == calls
            page.locator("#dataset-details-button").click()
            expect(page.locator("#dataset-details-dialog")).to_contain_text("not a measured eclipse epoch")
            page.get_by_role("button", name="Close dataset details").click()
            page.set_viewport_size({"width": 390, "height": 750})
            launch.click()
            expect(dialog).to_be_visible()
            m31 = dialog.locator("label").filter(has_text="Hβ continuum + primary RVs")
            expect(m31).to_have_count(1)
            expect(m31).to_contain_text("Johnson V model proxy")
            page.get_by_role("button", name="Close examples").click()
            load_example(page, "examples/observed-m31.json")
            expect(page.locator("#dataset-name")).to_contain_text("Johnson V model proxy")
            page.get_by_role("button", name="Results", exact=True).click()
            expect(export).to_be_enabled(timeout=15000)
            m31 = kernel.inputs[-1]
            assert len(m31["dataset"]["radial_velocity"]["rows"]) == 12
            assert m31["parameters"]["primary_teff"] == 48000
            page.goto(f"http://127.0.0.1:{server.server_port}/?example=hot-synthetic-ou5-V")
            expect(page.locator("#dataset-name")).to_have_text("Ou 5 · synthetic Johnson V")
            page.get_by_role("button", name="Results", exact=True).click()
            expect(export).to_be_enabled(timeout=15000)
            assert kernel.inputs[-1]["dataset"]["synthetic"]
            assert not errors, errors
            launcher.stop_lab()
            plain = launcher.start_lab(ROOT / "site", kernel=False)
            public = browser.new_page(viewport={"width": 1280, "height": 800})
            public.route("**/engine.worker.js*", lambda route: route.fulfill(
                body="self.onmessage=()=>{};", content_type="application/javascript"))
            public.goto(f"http://127.0.0.1:{plain.server_port}/")
            public.get_by_role("button", name="Examples", exact=True).click()
            options = public.locator("#examples-dialog input[type=radio]")
            expect(public.locator("#examples-dialog")).to_be_visible()
            plain_keys = set(options.evaluate_all("a=>a.map(x=>x.value)"))
            assert plain_keys == BASE, (plain_keys-BASE, BASE-plain_keys)
            expect(public.locator("#examples-groups")).not_to_contain_text("Hot compact binaries")
            browser.close()
    finally:
        launcher.stop_lab()
        if old_manifest is None:
            os.environ.pop("PHOEBE_HOT_PASSBAND_METADATA", None)
        else:
            os.environ["PHOEBE_HOT_PASSBAND_METADATA"] = old_manifest
    print("Visible native catalog, 17 standalone choices, observed examples and legacy fixture link passed.")


if __name__ == "__main__":
    main()

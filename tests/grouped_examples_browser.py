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
    "example.json", "examples/near-roche.json", "examples/grazing.json", "examples/mesh-grazing.json",
    "examples/deep-primary.json", "examples/eccentric.json", "examples/non-eclipsing.json",
    "examples/kepler-4544587.json", "examples/kepler-4544587-time.json", "kepler-tuned",
    "observed-sz-her", "observed-v1128-tau", "examples/observed-v2612-oph.json",
    "examples/observed-v693-cas-tess.json",
}
V1128_EXTRA = {'observed-v1128-tau-b': ('Johnson:B', 555), 'observed-v1128-tau-r': ('Cousins:R', 617)}
MORE_OBSERVED = {'examples/observed-j0016-sdss-u.json': 60, 'examples/observed-j0016-sdss-g.json': 60, 'examples/observed-j0016-sdss-r.json': 61, 'examples/observed-j0016-sdss-i.json': 61, 'examples/observed-j0016-sdss-z.json': 60, 'examples/observed-j0154-sdss-g.json': 61, 'examples/observed-j0154-sdss-r.json': 64, 'examples/observed-j0154-sdss-i.json': 63, 'examples/observed-j0154-sdss-z.json': 60, 'examples/observed-abcas-tess-s18.json': 3691, 'examples/observed-kw-per-johnson-u.json': 1196, 'examples/observed-kw-per-johnson-b.json': 1292, 'examples/observed-kw-per-johnson-v.json': 1295, 'examples/observed-as-eri-tess-s4.json':3684, 'examples/observed-j0154-2mass-j.json': 2961, 'examples/observed-j0154-2mass-h.json': 2962, 'examples/observed-j0154-2mass-k.json': 2956}
HOT = {row["path"] for row in json.loads((ROOT/"site/examples/hot-atlas.json").read_text())["examples"]
       if not row["path"].startswith("examples/hot-synthetic-")}
CALIBRATION = json.loads((ROOT/"site/examples/hot-preview-models.json").read_text())["models"][0]["table_sha256"]
FILTER_DATA = json.loads((ROOT / "site/examples/filter-comparison.json").read_text())
FILTERS = {"filter-" + band.lower().replace(":", "-"): band for band in
           FILTER_DATA["curves"]}
assert len(FILTERS)==21 and {"Cousins:R","SDSS:u","SDSS:i","SDSS:z","2MASS:J","2MASS:H","2MASS:Ks","INTWFC:i"} <= set(FILTERS.values())
SZ_HER = {"observed-sz-her-b": ("Johnson:B", 435), "observed-sz-her": ("Johnson:V", 437),
          "observed-sz-her-r": ("Cousins:R", 439), "observed-sz-her-i": ("Cousins:I", 417)}


class CatalogProbe(ProbeKernel):
    def __init__(self):
        super().__init__()
        self.inputs = []

    def stream(self, job_id, operation, payload):
        self.inputs.append(payload)
        yield from super().stream(job_id, operation, payload)

    @staticmethod
    def result(payload, fit=False):
        value = ProbeKernel.result(payload, fit)
        band = payload["parameters"].get("model_passband") or payload["dataset"].get("live_blackbody_passband")
        if band:
            value.update(passband=band, hot_atmosphere=payload["parameters"].get("hot_atmosphere"))
        return value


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
            load_example(page,'examples/observed-kw-per-johnson-v.json')
            expect(page.locator("#dataset-name")).to_have_text("KW Per · Johnson V")
            expect(export).to_be_enabled(timeout=15000)
            inclination=page.locator("#number-inclination")
            expect(inclination).to_be_enabled()
            with page.expect_request(lambda r: r.method == "POST" and r.url.endswith("/stream")
                                     and r.post_data_json.get("operation") == "compute", timeout=8000) as model_request:
                inclination.fill("86.5")
                inclination.dispatch_event("change")
            assert float(inclination.input_value()) == 86.5
            assert model_request.value.post_data_json["payload"]["parameters"]["inclination"] == 86.5
            expect(export).to_be_enabled(timeout=15000)
            load_example(page,"example.json")
            expect(page.locator("#dataset-name")).to_have_text("Example binary")
            expect(export).to_be_enabled(timeout=15000)
            launch = page.get_by_role("button", name="Examples", exact=True)
            launch.focus()
            launch.press("Enter")
            dialog = page.locator("#examples-dialog")
            expect(dialog).to_be_visible()
            assert dialog.locator("#examples-groups > details > summary").all_text_contents() == [
                "Compare filters", "Geometry demos", "Observed binaries", "Hot compact binaries"]
            keys = set(dialog.locator("input[type=radio]").evaluate_all("a=>a.map(x=>x.value)"))
            assert keys == BASE | HOT | set(V1128_EXTRA) | set(MORE_OBSERVED) | set(FILTERS) | set(SZ_HER) | {"examples/observed-g2837.json", "hot-g2837-preview"}, keys
            count = len(kernel.calls)
            dialog.get_by_text("Compare filters", exact=True).click()
            comparison = dialog.locator(".filter-comparison")
            expect(comparison.locator("svg")).to_have_count(len(FILTERS))
            names = comparison.locator("label strong").all_text_contents()
            assert names == sorted(names, key=str.casefold)
            assert set(comparison.locator("input").evaluate_all("a=>a.map(x=>x.value)")) == set(FILTERS)
            comparison.get_by_text("Johnson J", exact=True).click()
            expect(comparison.locator("label:has(input:checked)")).to_contain_text("17.6%")
            expect(page.locator("#dataset-name")).to_have_text("Example binary")
            assert len(kernel.calls) == count
            dialog.get_by_text("Compare filters", exact=True).click()
            hot = dialog.locator("details.examples-section").filter(
                has=page.get_by_text("Hot compact binaries", exact=True))
            hot.locator(":scope > summary").click()
            targets = hot.locator(":scope > div > details.examples-subgroup")
            assert targets.count() > 1
            counts = [target.locator("input").count() for target in targets.all()]
            assert 1 in counts and any(n > 1 for n in counts)
            groups = hot.locator(":scope > summary").bounding_box()
            subgroup = targets.first.locator("summary").bounding_box()
            assert subgroup["x"] - groups["x"] >= 12
            dialog.get_by_text("Observed binaries", exact=True).click()
            dialog.get_by_text("Kepler · KIC 4544587", exact=True).click()
            dialog.get_by_text("Kepler · Unfolded", exact=True).click()
            assert len(kernel.calls) == count
            expect(page.locator("#dataset-name")).to_have_text("Example binary")
            page.keyboard.press("Escape")
            expect(launch).to_be_focused()
            expect(dialog).to_be_hidden()
            picker = page.locator("#model-passband")
            model_labels = picker.locator("option").all_text_contents()
            assert model_labels == names
            assert page.locator("#multiband-method").count() == 0
            for key, band in FILTERS.items():
                load_example(page, key)
                expect(picker).to_have_value(band)
                expect(export).to_be_enabled(timeout=15000)
                expect(page.locator("#fit-button")).to_be_enabled()
                case = kernel.inputs[-1]
                data = case["dataset"]
                assert data["synthetic"] and "sigma" not in data and "integration_seconds" not in data
                assert data["observed_passband"] == data["native_passband"] == band
                assert case["parameters"] == dict(FILTER_DATA["truth"], model_passband=band)
                assert data["x"] == FILTER_DATA["phase"]
                assert data["y"] == FILTER_DATA["curves"][band]["flux"]
            for key, (band, count) in SZ_HER.items():
                load_example(page, key)
                expect(picker).to_have_value(band)
                expect(export).to_be_enabled(timeout=15000)
                expect(page.locator("#geometry-semi")).to_be_checked()
                expect(page.locator("#donor")).to_have_value("secondary")
                case = kernel.inputs[-1]
                data = case["dataset"]
                assert not data["synthetic"] and "sigma" not in data and len(data["x"]) == count
                assert data["observed_passband"] == case["parameters"]["model_passband"] == band
                assert data["period"] == .8180837 and data["epoch"] == 2454588.167997
            for key, (band, n) in V1128_EXTRA.items():
                load_example(page,key)
                expect(picker).to_have_value(band)
                expect(export).to_be_enabled(timeout=15000)
                data=kernel.inputs[-1]["dataset"]
                assert len(data["x"]) == n and not data["synthetic"] and data["observed_passband"] == band
                assert data["period"] == .305371 and data["epoch"] == 2454842.4996855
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
            for name, band in {
                "abell63-I": "Cousins:I", "g2837-B": "Johnson:B", "g2837-R": "Cousins:R",
                "g2837-i": "SDSS:i", "hen211-i": "SDSS:i", "hen2155-Hbc": "SDSS:g",
                "ou5-g": "SDSS:g", "ou5-r": "SDSS:r", "ou5-i": "SDSS:i",
            }.items():
                key = "examples/hot-atlas-" + name + ".json"
                original = json.loads((ROOT / "site" / key).read_text())
                load_example(page, key)
                expect(page.locator("#dataset-name")).to_have_text(original["name"])
                expect(page.locator("#model-passband")).to_have_value(band)
                expect(page.locator("#passband-comparison")).to_contain_text("approximation")
                expect(export).to_be_enabled(timeout=15000)
                expect(page.locator("#fit-button")).to_be_disabled()
                expect(page.locator("#range-inclination")).to_be_enabled()
                data = kernel.inputs[-1]["dataset"]
                assert data["observed_passband"] == original["band"]
                assert all(data.get(k) == original.get(k) for k in ("x","y","sigma","period","epoch","row_source"))
                assert "native_passband" not in data and "exposure_seconds" not in data
                params = kernel.inputs[-1]["parameters"]
                assert params["model_passband"] == band
                if name == "hen2155-Hbc":
                    assert data["published_starting_parameters"] == original["published_starting_parameters"]
                    assert params["radius_secondary"] == .22
                    assert params["temperature_ratio"] * params["primary_teff"] == 4000
                if name in ("abell63-I", "hen211-i"):
                    assert params["hot_atmosphere"] == "blackbody"
            for suffix, band, n in [('bp','BP',47), ('rp','RP',48)]:
                load_example(page, f'examples/observed-phr1040-gaia-{suffix}.json')
                expect(page.locator("#dataset-name")).to_contain_text('Gaia DR3 ' + band)
                expect(page.locator("#dataset-description")).to_contain_text(f"{n} points")
                expect(export).to_be_enabled(timeout=15000)
                data=kernel.inputs[-1]["dataset"]
                p=kernel.inputs[-1]["parameters"]
                assert data["observed_passband"] == p["model_passband"] == 'GaiaDR3:'+band
                assert p["hot_atmosphere"] == 'blackbody'
            for key,n in MORE_OBSERVED.items():
                load_example(page,key)
                expect(page.locator("#dataset-name")).to_contain_text('AS Eridani' if 'as-eri' in key else 'AB Cassiopeiae' if 'abcas' in key else 'SDSS J001641.03' if 'j0016' in key else 'KW Per' if 'kw-per' in key else '2MASS J01542930+0053266')
                expect(page.locator("#dataset-description")).to_contain_text(f"{n} points")
                expect(page.locator("#dataset-description")).to_contain_text("Editable trial model")
                expect(export).to_be_enabled(timeout=15000)
                data=kernel.inputs[-1]["dataset"]
                p=kernel.inputs[-1]["parameters"]
                assert data["observed_passband"] == p["model_passband"] and not data["model_disabled"]
                assert p["semidetached"] == any(x in key for x in ('abcas', 'as-eri', 'kw-per'))
                assert p["contact"] == ('j0016' in key)
                if '2mass-' in key:
                    assert p["model_passband"].startswith('2MASS:')
            # Paired blackbody presets compute on release, including the K2 trials.
            for slug, name, count, band in (
                ("th315-ogle-i", "Th 3-15 · OGLE I", 396, "OGLE-IV:I"),
                ("th315-k2-11a", "Th 3-15 · K2 Campaign 11a", 1043, "Kepler:mean"),
                ("th315-k2-11b", "Th 3-15 · K2 Campaign 11b", 2012, "Kepler:mean"),
                ("phr1040-gaia-g", "PHR J1040−5417 · Gaia DR3 G", 46, "GaiaDR3:G"),
            ):
                calls = len(kernel.inputs)
                load_example(page, "examples/observed-" + slug + ".json")
                expect(page.locator("#dataset-name")).to_have_text(name)
                expect(page.locator("#dataset-description")).to_contain_text(f"{count} points")
                expect(page.locator("#time-panel")).to_be_visible()
                expect(page.locator("#fit-button")).to_be_disabled()
                if band == "Kepler:mean":
                    expect(page.locator("#passband-comparison")).to_contain_text("29.4 min average")
                    expect(page.locator("#model-passband")).to_be_enabled()
                    expect(page.locator("#dataset-description")).to_contain_text("dilution unmodeled")
                expect(page.locator("#model-status-text")).to_contain_text(band, timeout=15000)
                expect(export).to_be_enabled()
                expect(page.locator("#saved-starter-key")).to_be_hidden()
                expect(page.locator("#hot-atmosphere")).to_be_disabled()
                expect(page.locator("#geometry-contact")).to_be_disabled()
                expect(page.locator("#passband-help")).to_contain_text("preview unavailable")
                assert page.locator("#multiband-method").count() == 0
                first = kernel.inputs[-1]
                if band == "Kepler:mean":
                    assert first["dataset"]["observed_passband"] == "K2 broad band"
                    assert first["dataset"]["integration_seconds"] == 1764
                    assert first["parameters"]["companion_atmosphere"] == "blackbody"
                else:
                    assert first["dataset"]["native_passband"] == band
                assert first["parameters"]["hot_atmosphere"] == "blackbody"
                assert first["parameters"]["distortion"]
                slider = page.locator("#range-inclination")
                slider.dispatch_event("pointerdown")
                slider.evaluate("el => {el.valueAsNumber -= 1; el.dispatchEvent(new Event('input',{bubbles:true}))}")
                page.wait_for_timeout(550)
                assert len(kernel.inputs) == calls + 1, "compute began mid-drag"
                slider.dispatch_event("pointerup")
                expect(page.locator("#model-status-text")).to_contain_text(band, timeout=15000)
                expect(export).to_be_enabled()
                expect(page.locator("#fit-button")).to_be_disabled()
                assert len(kernel.inputs) == calls + 2
                assert kernel.inputs[-1]["parameters"]["inclination"] != first["parameters"]["inclination"]
                assert kernel.inputs[-1]["parameters"]["model_passband"] == band
            # Changing the model band must not change the observed filter or
            # restore a cached curve from the wrong band.
            page.locator("#effects summary").click()
            picker = page.locator("#model-passband")
            expect(picker).to_have_value("GaiaDR3:G")
            expect(page.locator("#passband-comparison")).to_have_text("Observed: Gaia DR3 G · Model: Gaia DR3 G")
            picker.select_option("Johnson:V")
            expect(export).to_be_enabled(timeout=15000)
            assert kernel.inputs[-1]["parameters"]["model_passband"] == "Johnson:V"
            assert kernel.inputs[-1]["dataset"]["native_passband"] == "GaiaDR3:G"
            expect(page.locator("#passband-comparison")).to_have_text("Observed: Gaia DR3 G · Model: Johnson V (different filter)")
            page.get_by_role("button", name="Print report", exact=True).click()
            expect(page.locator("#print-report-content")).to_contain_text("comparison across filters")
            page.get_by_role("button",name="Close print report").click()
            picker.select_option("GaiaDR3:G")
            expect(export).to_be_enabled(timeout=15000)
            expect(page.locator("#passband-comparison")).to_have_text("Observed: Gaia DR3 G · Model: Gaia DR3 G")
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
            page.goto(f"http://127.0.0.1:{server.server_port}/?example=filter-johnson-j")
            expect(page.locator("#dataset-name")).to_have_text("Simulated binary · Johnson J")
            expect(picker).to_have_value("Johnson:J")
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
            assert plain_keys == BASE | set(V1128_EXTRA) | set(MORE_OBSERVED), plain_keys
            assert public.locator("#examples-groups > details > summary").all_text_contents() == [
                "Geometry demos", "Observed binaries"]
            browser.close()
    finally:
        launcher.stop_lab()
        if old_manifest is None:
            os.environ.pop("PHOEBE_HOT_PASSBAND_METADATA", None)
        else:
            os.environ["PHOEBE_HOT_PASSBAND_METADATA"] = old_manifest
    print("Visible native catalog, 21 standalone choices, observed examples and legacy fixture link passed.")


if __name__ == "__main__":
    main()

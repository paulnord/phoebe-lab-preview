"""Exercise header access and unabridged file notes on the native Colab bridge."""
import json
import os

from playwright.sync_api import expect, sync_playwright

from colab_ui_bridge_browser import ProbeKernel, ROOT, launcher


def main():
    kernel = ProbeKernel()
    server = launcher.start_lab(ROOT / "site", kernel=kernel)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get("PHOEBE_CHROMIUM"),
                                        args=["--no-sandbox", "--disable-dev-shm-usage"])
            page = browser.new_page(viewport={"width": 1280, "height": 780}, accept_downloads=True)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            expect(page.locator("#export-button")).to_be_enabled(timeout=15000)
            expect(page.locator("#native-button")).to_be_hidden()
            expect(page.get_by_text("See the stars in the light.", exact=True)).to_have_count(0)
            ids = ("[data-open-orbit].workbench-stars", "#print-report-button", "#import-button", "#browse-examples")
            expect(page.locator("[data-jump-to]")).to_have_count(0)
            for width in (1550, 1280, 390, 320):
                page.set_viewport_size({"width": width, "height": 780})
                expect(page.locator("#plot-action-bar")).to_be_visible()
                page.evaluate("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
                boxes = [page.locator(selector).bounding_box() for selector in ids]
                assert len({b["y"] for b in boxes}) == 1, boxes
                assert {b["height"] for b in boxes} == {32}, boxes
                expect(page.locator("#plot-action-bar button:visible")).to_have_count(4)
                bar = page.locator("#plot-action-bar").bounding_box()
                assert abs(boxes[0]["x"] - bar["x"]) <= 1, boxes
                assert abs(boxes[-1]["x"] + boxes[-1]["width"] - bar["x"] - bar["width"]) <= 1, boxes
                # Compare with the actual content edge, not just the toolbar's own width.
                if width > 1100:
                    content = page.locator(".dataset-strip").bounding_box()
                    assert abs(bar["x"] - content["x"]) <= 1, (bar, content)
                    assert abs(bar["x"] + bar["width"] - content["x"] - content["width"]) <= 1, (bar, content)
                else:
                    inset = page.locator("#mobile-plot-actions").evaluate("el=>parseFloat(getComputedStyle(el).paddingRight)")
                    assert abs(bar["x"] + bar["width"] - width + inset) <= 1, bar
                assert [b["x"] for b in boxes] == sorted(b["x"] for b in boxes)
                assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
            trigger = page.locator("#dataset-details-button")
            dialog = page.locator("#dataset-details-dialog")
            comments = page.locator("#dataset-details-text")
            original = json.loads((ROOT / "site/example.json").read_text())
            before = list(kernel.calls)
            trigger.focus()
            trigger.press("Enter")
            expect(dialog).to_be_visible()
            expect(comments).to_contain_text(original["description"])
            page.keyboard.press("Escape")
            expect(trigger).to_be_focused()
            assert kernel.calls == before

            lines = ["First line: " + "A long comment. " * 35, "", "Final line: <b>plain text</b>"]
            raw = "\n".join(["# " + lines[0], "#", "# " + lines[2], "phase,flux"] +
                            [f"{i/8},{1+i/100}" for i in range(8)])

            def load_file(name, mime, data):
                page.locator("#import-button").click()
                page.locator("#data-file").set_input_files({"name": name, "mimeType": mime, "buffer": data})
                if name.endswith(".csv"):
                    page.locator("#load-file-button").click()
                expect(page.locator("#import-dialog")).to_be_hidden()

            load_file("test-observations.csv", "text/csv", raw.encode())
            trigger.click()
            expect(page.locator("#dataset-details-title")).to_have_text("test-observations.csv")
            assert comments.text_content() == "\n".join(lines)
            expect(comments.locator("b")).to_have_count(0)
            page.get_by_role("button", name="Close dataset details").click()
            with page.expect_download() as download:
                page.locator("#save-button").click()
            saved = download.value.path().read_bytes()
            project = json.loads(saved)
            assert project["dataset"]["comments"] == "\n".join(lines)
            project["dataset"]["name"] = "Restored test"
            load_file("saved.json", "application/json", json.dumps(project).encode())
            trigger.click()
            expect(page.locator("#dataset-details-title")).to_have_text("Restored test")
            assert comments.text_content() == "\n".join(lines)
            assert not errors, errors
            browser.close()
    finally:
        launcher.stop_lab()
    print("Colab toolbar alignment, full comments, literal text, and session roundtrip passed.")


if __name__ == "__main__":
    main()

"""Check automatic hot-star previews and native handoff in the development workbench."""
import json
import os
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright

from colab_ui_bridge_browser import launcher
from ordinary_preview_browser import NativeProbe, drag

SITE = Path(__file__).resolve().parents[1] / 'site'


def main():
    validation = json.loads((SITE / 'experiment/hot-wide/validation.json').read_text())
    tables = {name: {'sha256': digest, 'timestamp': 'test'} for name, digest in validation['table_sha256'].items()}
    kernel = NativeProbe()
    with patch.dict(os.environ, PHOEBE_HOT_PASSBAND_METADATA=json.dumps(tables)):
        server = launcher.start_lab(SITE, kernel=kernel)
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=os.getenv('PHOEBE_CHROMIUM'),
                                                     args=['--no-sandbox','--disable-dev-shm-usage'])
                page = browser.new_page()
                requests, errors = [], []
                page.on('request', lambda req: requests.append(req.url))
                page.on('pageerror', lambda err: errors.append(str(err)))
                page.goto(f'http://127.0.0.1:{server.server_port}/?example=hot-atlas-ou5-g')
                name = page.locator('#dataset-name')
                exact = page.locator('#export-button')
                legend = page.locator('.chart-legend span:last-child')
                expect(name).to_contain_text('Sloan')
                expect(exact).to_be_enabled(timeout=20000)
                expect(page.locator('#model-passband')).to_have_value('SDSS:g')
                assert not any('/hot-wide/candidate' in url or '/ordinary/candidate' in url for url in requests)

                example = 'examples/hot-synthetic-abell46-V.json'
                page.goto(f'http://127.0.0.1:{server.server_port}/?example=hot-synthetic-abell46-V')
                expect(name).to_contain_text('Abell 46')
                expect(exact).to_be_enabled(timeout=20000)
                # The wide hot-star model is the Classic V option in 0.2.6.
                page.locator('#effects').evaluate('e=>e.open=true')
                page.locator('#multiband-method').select_option('corrected')
                slider = page.locator('#range-inclination')
                drag(slider, 71.1)
                expect(legend).to_contain_text('Red · unvalidated · wide hot-star')
                expect(exact).to_be_disabled()
                expect(page.locator('#rms-stat')).to_have_text('—')
                saved = json.loads((SITE / example).read_text())['starting_parameters']
                number = page.locator('#number-inclination')
                number.fill(str(saved['inclination']))
                number.dispatch_event('change')
                expect(legend).to_contain_text('Green · tested · wide hot-star')
                slider.dispatch_event('pointerup')
                expect(exact).to_be_enabled(timeout=20000)

                kernel.refuse = True
                drag(slider, 72.0)
                slider.dispatch_event('pointerup')
                expect(page.locator('#model-status-text')).to_contain_text('atmosphere table')
                expect(legend).not_to_contain_text('wide hot-star')
                expect(exact).to_be_disabled()
                expect(page.locator('#rms-stat')).to_have_text('—')
                kernel.refuse = False
                drag(slider, 72.1)
                expect(legend).to_contain_text('wide hot-star')
                slider.dispatch_event('pointerup')
                expect(exact).to_be_enabled(timeout=20000)
                assert sum('/hot-wide/candidate.json.gz' in url for url in requests) == 1
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
            server.server_close()
    print('Automatic hot previews, green and red guides, native handoff, passband gating and refusal recovery passed.')


if __name__ == '__main__':
    main()

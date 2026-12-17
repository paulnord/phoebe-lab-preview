"""Exercise real multiband inference, filter changes and exact handoff in the Dev 0.2 UI."""
import json
import os

from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ROOT, launcher
from grouped_examples_browser import CatalogProbe
from examples_picker_helpers import load_example


def main():
    hashes = json.loads((ROOT / 'site/experiment/hot-wide/validation.json').read_text())['table_sha256']
    os.environ['PHOEBE_HOT_PASSBAND_METADATA'] = json.dumps({k: {'sha256': v} for k, v in hashes.items()})
    kernel = CatalogProbe()
    server = launcher.start_lab(ROOT / 'site', kernel=kernel, joint_hot=True)
    errors, warnings = [], []
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.environ.get('PHOEBE_CHROMIUM'),
                                                 args=['--no-sandbox', '--disable-dev-shm-usage'])
            page = browser.new_page(viewport={'width': 1350, 'height': 1000})
            page.on('pageerror', lambda err: errors.append(str(err)))
            page.on('console', lambda msg: warnings.append(msg.text) if msg.type == 'warning' else None)
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            export = page.locator('#export-button')
            fit = page.locator('#fit-button')
            picker = page.locator('#model-passband')
            method = page.locator('#multiband-method')
            slider = page.locator('#range-inclination')
            legend = page.locator('.chart-legend span:last-child')
            expect(export).to_be_enabled(timeout=15000)
            expect(page.locator('.model-toolbar .eyebrow')).to_have_text('DEV 0.2.6 · 21 FILTERS')
            page.locator('#effects summary').click()
            expect(picker).to_have_value('Johnson:V')
            expect(method).to_have_value('direct')
            bands = json.loads((ROOT / 'site/experiment/classic-multiband/manifest.json').read_text())['bands']
            manifest = json.loads((ROOT / 'site/experiment/classic-multiband/manifest.json').read_text())
            available = {b:manifest['validated'][b]['detached'] for b in bands[13:]}
            native_only = [b for b,methods in available.items() if not methods]
            choices = picker.evaluate('s=>[...s.options].filter(o=>!o.disabled).map(o=>o.value)')
            assert len(choices) == 21 and set(choices) == set(bands)
            assert choices == page.locator('#import-passband').evaluate('s=>[...s.options].map(o=>o.value).filter(Boolean)')

            def drag(text):
                before = len(kernel.inputs)
                slider.dispatch_event('pointerdown')
                slider.evaluate("""s=>{s.valueAsNumber -= .1;s.dispatchEvent(new Event('input',{bubbles:true}))}""")
                expect(legend).to_contain_text(text, timeout=10000)
                expect(export).to_be_disabled()
                expect(fit).to_be_disabled()
                assert len(kernel.inputs) == before
                if text != 'Classic V unavailable':
                    assert page.locator('#light-curve').evaluate('c=>c.chart.data.model_at_data.every(Number.isFinite)')
                if os.environ.get('MB_SCREENSHOT') and picker.input_value()=='Johnson:B':
                    page.screenshot(path=os.environ['MB_SCREENSHOT'])
                slider.dispatch_event('pointerup')
                expect(export).to_be_enabled(timeout=15000)
                assert len(kernel.inputs) == before+1
                assert kernel.inputs[-1]['parameters']['model_passband'] == picker.input_value()

            for band in native_only:
                picker.select_option(band)
                expect(export).to_be_enabled(timeout=15000)
                expect(fit).to_be_disabled()
                expect(page.locator('#multiband-controls')).to_be_hidden()
                assert kernel.inputs[-1]['parameters']['model_passband'] == band
                before = len(kernel.inputs)
                slider.dispatch_event('pointerdown')
                slider.evaluate("s=>{s.valueAsNumber -= .1;s.dispatchEvent(new Event('input',{bubbles:true}))}")
                expect(export).to_be_disabled()
                assert len(kernel.inputs) == before
                slider.dispatch_event('pointerup')
                expect(export).to_be_enabled(timeout=15000)
                assert len(kernel.inputs)==before+1
                assert kernel.inputs[-1]['parameters']['model_passband'] == band
            picker.select_option('Johnson:V')
            expect(export).to_be_enabled()
            assert len(bands)==21 and len(set(bands))==21
            for band,methods in available.items():
                if not methods:continue
                picker.select_option(band)
                expect(export).to_be_enabled(timeout=15000)
                assert set(method.evaluate('s=>[...s.options].filter(o=>!o.disabled).map(o=>o.value)'))==set(methods)
                expect(method).to_have_value('direct' if 'direct' in methods else 'corrected')
                for name in methods:
                    if method.input_value()!=name:method.select_option(name)
                    drag('experimental ' + picker.locator('option:checked').inner_text() + ' · ' + ('Direct' if name=='direct' else 'Classic + Δ'))
                if len(methods)>1:method.select_option('direct')
            picker.select_option('Johnson:V')
            expect(export).to_be_enabled()
            expect(method).to_have_value('direct')
            method.select_option('corrected')
            for band in bands[1:13]:
                before_settings = dict(kernel.inputs[-1]['parameters'])
                picker.select_option(band)
                expect(export).to_be_enabled(timeout=15000)
                expect(fit).to_be_disabled()
                after_settings = dict(kernel.inputs[-1]['parameters'])
                for settings in (before_settings,after_settings):
                    settings.pop('model_passband',None)
                assert before_settings == after_settings,band
                label = picker.locator('option:checked').inner_text()
                drag('experimental ' + label + ' · Classic + Δ')
                expect(page.locator('#passband-comparison')).to_contain_text('different filter')
            before = len(kernel.inputs)
            method.select_option('direct')
            expect(page.locator('#preview-agreement')).to_contain_text('Direct vs PHOEBE')
            assert len(kernel.inputs) == before
            drag('experimental Kepler / K2 · Direct')
            picker.select_option('Johnson:V')
            expect(export).to_be_enabled()
            drag('experimental Johnson V · Direct')
            expect(fit).to_be_enabled()

            load_example(page, 'examples/observed-v693-cas-tess.json')
            expect(picker).to_have_value('TESS:T')
            expect(method).to_have_value('direct')
            expect(export).to_be_enabled()
            expect(fit).to_be_enabled()
            expect(page.locator('#passband-comparison')).to_have_text('Observed: TESS · Model: TESS')
            method.select_option('direct')
            drag('experimental TESS · Direct')
            with page.expect_download() as download:
                export.click()
            csv = download.value.path().read_text().splitlines()
            assert csv[0].endswith(',passband') and all(s.endswith(',TESS:T') for s in csv[1:])
            load_example(page, 'examples/observed-g2837.json')
            expect(page.locator('#dataset-name')).to_contain_text('G283.7')
            expect(picker).to_have_value('Johnson:V')
            expect(export).to_be_enabled()
            picker.select_option('SDSS:g')
            expect(export).to_be_enabled()
            # The joint V baseline is restricted to the reference TMAP helium abundance.
            expect(picker).to_have_value('SDSS:g')
            page.locator('#hot-helium').evaluate("s=>{s.value='-1.1';s.dispatchEvent(new Event('change'))}")
            expect(export).to_be_enabled()
            method.select_option('corrected')
            drag('Classic V unavailable')
            method.select_option('direct')
            drag('experimental SDSS g · Direct')
            expect(fit).to_be_disabled()
            assert not errors, errors
            assert not warnings, warnings
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        if errors or warnings:
            print(errors, warnings)
    print('All twelve corrections, direct previews, native handoff, TESS export and hot geometry passed.')


if __name__ == '__main__':
    main()

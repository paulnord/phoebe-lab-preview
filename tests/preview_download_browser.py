"""Exercise delayed, failed, cached and out-of-order model transfers in the native UI."""
import hashlib
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

from colab_ui_bridge_browser import ROOT, launcher
from examples_picker_helpers import load_example
from grouped_examples_browser import CatalogProbe


# Split real model responses into two pieces. The test controls the second half.
INTERCEPT = """() => {
  const request = window.fetch;
  window.requests = {};
  window.release = {};
  window.intercept = {};
  window.fetch = async (url, ...args) => {
    const file = String(url).split('/').at(-1);
    requests[file] = (requests[file] || 0) + 1;
    const mode = intercept[file];
    delete intercept[file];
    if (!mode) return request(url, ...args);
    if (mode === 'fail') return new Response('', {status:503});
    const response = await request(url, ...args);
    const bytes = new Uint8Array(await response.arrayBuffer());
    if (mode === 'corrupt') {
      bytes[0] ^= 1;
      return new Response(bytes);
    }
    const half = Math.floor(bytes.length/2);
    return new Response(new ReadableStream({start(c) {
      c.enqueue(bytes.slice(0, half));
      release[file] = () => { c.enqueue(bytes.slice(half)); c.close(); };
    }}), {headers:mode === 'unknown' ? {} : {'Content-Length':String(bytes.length)}});
  };
}"""


class PreviewProbe(CatalogProbe):
    @staticmethod
    def result(payload, fit=False):
        result = CatalogProbe.result(payload, fit)
        if payload['dataset'].get('exposure_seconds'):
            result['integration_method'] = 'per_exposure_gauss_legendre'
            result['comparison']['exposure_seconds'] = payload['dataset']['exposure_seconds']
        return result


def run():
    # Startup checks the model loader itself as well as the weights.
    directory = ROOT / 'site/experiment/classic-multiband'
    for name, digest in json.loads((directory / 'manifest.json').read_text())['sha256'].items():
        assert hashlib.sha256((directory / name).read_bytes()).hexdigest() == digest, name
    hashes = json.loads((ROOT / 'site/experiment/hot-wide/validation.json').read_text())['table_sha256']
    os.environ['PHOEBE_HOT_PASSBAND_METADATA'] = json.dumps({k: {'sha256': v} for k,v in hashes.items()})
    kernel = PreviewProbe()
    server = launcher.start_lab(ROOT / 'site', kernel=kernel, joint_hot=True)
    errors = []
    try:
        with sync_playwright() as driver:
            browser = driver.chromium.launch(executable_path=os.environ.get('PHOEBE_CHROMIUM'),
                                             args=['--no-sandbox', '--disable-dev-shm-usage'])
            page = browser.new_page(viewport={'width': 1280, 'height': 900})
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            row = page.locator('#preview-download')
            label = row.get_by_role('status')
            retry = row.get_by_role('button', name='Retry preview download')
            bar = row.locator('progress')
            band = page.locator('#model-passband')
            assert page.locator('#multiband-method').count() == 0
            export = page.locator('#export-button')

            def check(state, text):
                expect(row).to_be_visible()
                expect(row).to_have_attribute('data-state', state)
                expect(label).to_have_text(text)
                if os.environ.get('PREVIEW_SHOTS'):
                    path = Path(os.environ['PREVIEW_SHOTS']) / (state+'-'+str(len(kernel.inputs))+'.png')
                    page.locator('#effects').screenshot(path=str(path))

            expect(export).to_be_enabled(timeout=15000)
            page.locator('#effects summary').click()
            check('ready', 'Ready · Johnson V')
            page.evaluate(INTERCEPT)
            page.evaluate("intercept['detached--SDSS_i.npz']='pause'")
            band.select_option('SDSS:i')
            expect(export).to_be_enabled()
            check('loading', 'Downloading · SDSS i')
            primary = (directory / 'detached--SDSS_i.npz').stat().st_size
            correction = (directory / 'grazing-SDSS_i.npz').stat().st_size
            total, loaded = primary + correction, primary//2 + correction
            expect(row.locator('.preview-size')).to_have_text(f'{loaded/1e6:.1f} MB of {total/1e6:.1f} MB')
            assert abs(bar.evaluate('p=>p.position')-loaded/total) < .001
            page.evaluate("release['detached--SDSS_i.npz']()")
            check('ready', 'Ready · SDSS i')
            expect(bar).to_be_hidden()
            band.select_option('Johnson:V')
            check('ready', 'Ready · Johnson V · cached')
            band.select_option('SDSS:i')
            check('ready', 'Ready · SDSS i · cached')
            assert page.evaluate("requests['detached--SDSS_i.npz']") == 1

            # The selected band's download can fail independently of native work.
            page.evaluate("intercept['detached--Cousins_R.npz']='fail'")
            band.select_option('Cousins:R')
            check('failed', 'Download failed · Cousins R')
            expect(export).to_be_enabled()
            before = len(kernel.inputs)
            retry.click()
            check('ready', 'Ready · Cousins R')
            expect(retry).to_be_hidden()
            expect(export).to_be_enabled()
            assert len(kernel.inputs) == before
            assert page.evaluate("requests['detached--Cousins_R.npz']") == 2

            page.evaluate("intercept['detached--SDSS_u.npz']='unknown'")
            band.select_option('SDSS:u')
            check('loading', 'Downloading · SDSS u')
            unknown_loaded = ((directory / 'detached--SDSS_u.npz').stat().st_size//2
                              + (directory / 'grazing-SDSS_u.npz').stat().st_size)
            expect(row.locator('.preview-size')).to_have_text(f'{unknown_loaded/1e6:.1f} MB')
            assert bar.evaluate('p=>p.position') == -1
            band.select_option('2MASS:J')
            check('ready', 'Ready · 2MASS J')
            page.evaluate("release['detached--SDSS_u.npz']()")
            expect(export).to_be_enabled()
            check('ready', 'Ready · 2MASS J')
            band.select_option('SDSS:u')
            check('ready', 'Ready · SDSS u · cached')

            load_example(page, 'examples/observed-phr1040-gaia-g.json')
            assert page.locator('#multiband-method').count() == 0
            check('native', 'Native PHOEBE only · Gaia DR3 G')
            load_example(page, 'examples/observed-th315-k2-11a.json')
            check('native', 'Native PHOEBE only · Kepler / K2')
            page.evaluate("intercept['intwfc_i.bin']='corrupt'")
            load_example(page, 'examples/ou5-int-wfc-i.json')
            assert page.locator('#multiband-method').count() == 0
            check('failed', 'Download failed · INT/WFC i')
            retry.click()
            check('ready', 'Ready · INT/WFC i')
            incl = page.locator('#range-inclination')
            incl.dispatch_event('pointerdown')
            for angle, state, text in [(76, 'native', 'Native PHOEBE only'), (78, 'ready', 'Ready'), (82, 'ready', 'Ready')]:
                incl.evaluate(" (e,v)=>{e.value=v;e.dispatchEvent(new Event('input',{bubbles:true}))}", angle)
                if angle == 76:
                    expect(page.locator('.chart-legend span:last-child')).to_contain_text('77.1°–87.1°')
                check(state, text+' · INT/WFC i')
            incl.dispatch_event('pointerup')
            band.select_option('2MASS:J')
            check('ready', 'Ready · 2MASS J')
            band.select_option('INTWFC:i')
            check('ready', 'Ready · INT/WFC i · cached')
            assert page.evaluate("requests['intwfc_i.bin']") == 2
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        if errors:
            print(errors)
    print('Preview progress, cache, HTTP and checksum retries, passband switching and coverage passed.')


if __name__ == '__main__':
    run()

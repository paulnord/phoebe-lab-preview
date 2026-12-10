"""Automatic ordinary-binary previews, confidence styling, native handoff and recovery."""
import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ProbeKernel, launcher

ROOT = Path(__file__).resolve().parents[1]
# Rounded development inputs. These are independent of the sealed test.
GAP = dict(inclination=66.8, radius_primary=.14242, radius_secondary=.10637,
           temperature_ratio=1.35794, mass_ratio=.96741, eccentricity=0, omega=90,
           period=8.53029, epoch=0, primary_mass=.55, primary_teff=3844.18,
           contact=False, semidetached=False, donor='primary', fillout_factor=.25,
           irradiation=False, distortion=False)
PARTIAL = dict(GAP, inclination=79.35, radius_primary=.165975, radius_secondary=.138568,
               temperature_ratio=.863066, mass_ratio=.198478, period=68.69378,
               primary_mass=1.2, primary_teff=6300, distortion=True, irradiation=True)
TESTED = dict(GAP, inclination=59.2, radius_primary=.177001, radius_secondary=.21167,
              temperature_ratio=.858247, mass_ratio=.344818, period=2.08837,
              primary_mass=1.2, primary_teff=6300)
WIDE_SEMI = dict(GAP, semidetached=True, donor='secondary', inclination=82.35,
                 radius_primary=.428, radius_secondary=.17, temperature_ratio=.817,
                 mass_ratio=.408, period=2.127, primary_mass=1.50, primary_teff=5982)


class NativeProbe(ProbeKernel):
    refuse = False

    def stream(self, job_id, operation, payload):
        if self.refuse and operation == 'compute':
            raise ValueError('The selected atmosphere table does not cover the primary surface gravity.')
        yield from super().stream(job_id, operation, payload)


def load_input(page, name, p):
    phases = [j/64-.5 for j in range(65)]
    data = dict(name=name, x_kind='phase', y_kind='flux', x=phases, y=[1.0]*len(phases))
    session = dict(schema='phoebe-lab-session-v1', parameters=p, reset_parameters=p, dataset=data)
    page.locator('#import-button').click()
    page.locator('#data-file').set_input_files(dict(name='binary.json', mimeType='application/json',
                                                  buffer=json.dumps(session).encode()))
    expect(page.locator('#dataset-name')).to_contain_text(name)
    expect(page.locator('#export-button')).to_be_enabled(timeout=20000)


def drag(slider, value):
    slider.dispatch_event('pointerdown')
    slider.evaluate("(el,value)=>{el.value=value; el.dispatchEvent(new Event('input',{bubbles:true}));}", value)


def main():
    kernel = NativeProbe()
    server = launcher.start_lab(ROOT / 'site', kernel=kernel)
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv('PHOEBE_CHROMIUM'),
                                                  args=['--no-sandbox','--disable-dev-shm-usage'])
            page = browser.new_page()
            requests, errors = [], []
            page.on('request', lambda req: requests.append(req.url))
            page.on('pageerror', lambda exc: errors.append(str(exc)))
            page.add_init_script("""
              localStorage.setItem('phoebe.plot.settings', JSON.stringify({preview:false}));
              window.Worker=class {constructor(){throw Error('Unexpected browser PHOEBE worker')}};
              const stroke=CanvasRenderingContext2D.prototype.stroke;
              CanvasRenderingContext2D.prototype.stroke=function(...args){
                if(this.canvas.id==='light-curve' && this.lineWidth===12)
                  window.previewStroke=[this.strokeStyle,this.getLineDash()];
                return stroke.apply(this,args);
              };
            """)
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            expect(page.locator('#export-button')).to_be_enabled(timeout=20000)
            legend = page.locator('.chart-legend span:last-child')
            slider = page.locator('#range-inclination')
            expect(page.locator('#show-preview, #ordinary-preview, #hot-wide-preview')).to_have_count(0)
            load_input(page, 'Gap example', GAP)
            before = len(kernel.calls)
            drag(slider,66.9)
            expect(legend).to_contain_text('Red · unvalidated ordinary-binary')
            expect(page.locator('#export-button')).to_be_disabled()
            assert page.evaluate('window.previewStroke') == ['#c43d3d', []]
            assert not any('/hot-wide/candidate' in url for url in requests)
            assert len(kernel.calls)==before
            slider.dispatch_event('pointerup')
            expect(page.locator('#export-button')).to_be_enabled(timeout=20000)
            assert any(call[1]=='compute' for call in kernel.calls[before:])
            expect(legend).not_to_contain_text('ordinary-binary')

            load_input(page, 'Tested shipped range', TESTED)
            drag(slider,59.3)
            assert page.evaluate('window.previewStroke') == ['#248a5a', []]
            slider.dispatch_event('pointerup')
            expect(page.locator('#export-button')).to_be_enabled(timeout=20000)
            load_input(page, 'Partial shipped example', PARTIAL)
            drag(slider,79.5)
            expect(legend).to_contain_text('Red · shipped preview')
            expect(legend).to_contain_text('omitted')
            assert page.evaluate('window.previewStroke') == ['#c43d3d', []]
            kernel.refuse = True
            slider.dispatch_event('pointerup')
            expect(legend).to_contain_text('native atmosphere refused',timeout=20000)
            expect(page.locator('#model-status-text')).to_contain_text('atmosphere table')
            expect(page.locator('#export-button')).to_be_disabled()
            expect(page.locator('#fit-button')).to_be_disabled()
            expect(page.locator('#rms-stat')).to_have_text('—')
            assert page.evaluate('window.previewStroke') == ['#c43d3d', []]
            drag(slider,79.6)
            expect(legend).not_to_contain_text('native atmosphere refused')
            kernel.refuse = False
            slider.dispatch_event('pointerup')
            expect(page.locator('#export-button')).to_be_enabled(timeout=20000)

            unavailable = '**/experiment/ordinary/candidate-pilot.json.gz'
            page.route(unavailable,lambda route:route.fulfill(status=503, body='Unavailable'))
            load_failed = lambda msg: 'ordinary-binary preview unavailable' in msg.text
            with page.expect_event('console', predicate=load_failed):
                page.reload()
            expect(page.locator('#export-button')).to_be_enabled(timeout=20000)
            load_input(page, 'Retry example', GAP)
            with page.expect_event('console', predicate=load_failed):
                drag(slider, 66.9)
            expect(legend).not_to_contain_text('ordinary-binary')
            slider.dispatch_event('pointerup')
            expect(page.locator('#export-button')).to_be_enabled(timeout=20000)
            page.unroute(unavailable)
            drag(slider, 67.0)
            expect(legend).to_contain_text('Red · unvalidated ordinary-binary')
            slider.dispatch_event('pointerup')
            expect(page.locator('#export-button')).to_be_enabled(timeout=20000)
            load_input(page, 'Wide semi-detached system', WIDE_SEMI)
            radius=page.locator('#range-radius_primary')
            drag(radius,.430)
            expect(legend).to_contain_text('Red · unvalidated ordinary-binary')
            expect(page.locator('#export-button')).to_be_disabled()
            radius.dispatch_event('pointerup')
            expect(page.locator('#export-button')).to_be_enabled(timeout=20000)
            assert not errors, errors
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
    print('Automatic ordinary previews, legacy plot preferences, native handoff, refusal and download retry passed.')


if __name__ == '__main__':
    main()

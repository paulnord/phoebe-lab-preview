"""Exercise all five choices through the Colab HTTP bridge with real inference weights."""
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ProbeKernel, launcher

ROOT = Path(__file__).resolve().parents[1]


def main():
    kernel = ProbeKernel()
    server = launcher.start_lab(ROOT / 'site', kernel=kernel, joint_hot=True, preview_models=True)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, executable_path=os.environ.get('PHOEBE_CHROMIUM'),
                                         args=['--no-sandbox', '--disable-dev-shm-usage'])
            page = browser.new_page(viewport={'width': 1280, 'height': 950})
            errors, requests = [], []
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.on('request', lambda r: requests.append(r.post_data_json) if r.url.endswith('/_phoebe_native/preview') else None)
            page.add_init_script('''const originalFetch=window.fetch;
              window.fetch=async (...args)=>{
                const response=await originalFetch(...args);
                if (String(args[0]).endsWith('/_phoebe_native/preview') && JSON.parse(args[1].body).model==='dense' && !window.gateUsed) {
                  window.gateUsed=true;await new Promise(resolve=>{window.releaseDense=resolve});
                }
                return response;
              };''')
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            chooser = page.get_by_label('Preview model', exact=True)
            status = page.locator('#forward-model-status')
            export = page.locator('#export-button')
            expect(chooser).to_be_visible()
            expect(chooser).to_have_value('classic')
            assert chooser.locator('option').evaluate_all('(options)=>options.map(o=>o.value)') == ['classic', 'dense', 'wide', 'deep', 'circular']
            expect(export).to_be_enabled(timeout=30000)
            assert not requests
            native_calls = list(kernel.calls)
            canvas = page.locator('#light-curve')
            native_plot = canvas.evaluate('c=>c.toDataURL()')
            chooser.select_option('dense')
            page.wait_for_function('typeof window.releaseDense === "function"', timeout=30000)
            chooser.select_option('wide')
            page.evaluate('window.releaseDense()')
            expect(status).to_have_text('Wide preview · Johnson V · 512 phases', timeout=30000)
            for model in ['deep', 'circular', 'dense']:
                chooser.select_option(model)
                expect(status).to_have_text(model.capitalize()+' preview · Johnson V · 512 phases', timeout=30000)
                expect(page.locator('#residual-summary')).to_contain_text(model.capitalize()+' preview + PHOEBE')
                assert canvas.evaluate('c=>c.toDataURL()') != native_plot
                expect(export).to_be_enabled()
            assert [r['model'] for r in requests] == ['dense', 'wide', 'deep', 'circular']
            assert all(set(r)=={'model','parameters','passband','quality'} and r['parameters']==requests[0]['parameters'] for r in requests)
            chooser.select_option('classic')
            expect(status).to_be_empty()
            assert canvas.evaluate('c=>c.toDataURL()') == native_plot
            assert kernel.calls == native_calls and not errors, (kernel.calls, native_calls, errors)
            browser.close()
    finally:
        launcher.stop_lab()
    print('Five preview choices, delayed-response switching, native chart restoration and native export passed.')


if __name__ == '__main__':
    main()

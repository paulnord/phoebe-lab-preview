"""Exercise local previews during a held drag, asynchronous startup and the native handoff."""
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
            page.on('request', lambda r: requests.append(r.url) if r.method=='POST' and r.url.endswith('/preview') else None)
            page.add_init_script('''const originalFetch=window.fetch;
              window.fetch=async (...args)=>{
                const response=await originalFetch(...args);
                if (String(args[0]).endsWith('/dense.npz')) await new Promise(resolve=>{window.releaseDense=resolve});
                return response;
              };''')
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            chooser = page.get_by_label('Preview model', exact=True)
            status = page.locator('#forward-model-status')
            export = page.locator('#export-button')
            expect(chooser).to_have_value('classic')
            assert chooser.locator('option').evaluate_all('(opts)=>opts.map(o=>o.value)') == ['classic','dense','wide','deep','circular']
            expect(export).to_be_enabled(timeout=30000)
            native_calls = list(kernel.calls)
            canvas = page.locator('#light-curve')
            native_plot = canvas.evaluate('c=>c.toDataURL()')
            chooser.select_option('dense')
            page.wait_for_function('typeof window.releaseDense === "function"', timeout=30000)
            chooser.select_option('wide')
            expect(status).to_have_text('Wide preview · Johnson V · 512 phases', timeout=30000)
            page.evaluate('window.releaseDense()')
            for model in ['deep', 'circular', 'dense']:
                chooser.select_option(model)
                expect(status).to_have_text(model.capitalize()+' preview · Johnson V · 512 phases', timeout=30000)
                expect(page.locator('#residual-summary')).to_contain_text(model.capitalize()+' preview + PHOEBE')
                assert canvas.evaluate('c=>c.toDataURL()') != native_plot
                expect(export).to_be_enabled()
            chooser.select_option('classic')
            expect(status).to_be_empty()
            assert canvas.evaluate('c=>c.toDataURL()') == native_plot
            assert kernel.calls == native_calls
            page.locator('#inclination-span').select_option('full')
            chooser.select_option('circular')
            expect(status).to_contain_text('512 phases')
            page.context.set_offline(True)
            slider=page.locator('#range-inclination')
            slider.dispatch_event('pointerdown')
            # A different curve must reach the canvas during each input handler, before pointer-up, even offline.
            drawn=slider.evaluate('''s=>{const canvas=document.querySelector('#light-curve'),draw=[];
              const stroke=CanvasRenderingContext2D.prototype.stroke;
              CanvasRenderingContext2D.prototype.stroke=function(...a){if(this.canvas===canvas && this.strokeStyle==='#b85b1c')draw.push(s.value);return stroke.apply(this,a)};
              try {for(const value of [78,80,82,84]){s.value=value;s.dispatchEvent(new Event('input',{bubbles:true}));}
                return [...new Set(draw)];}finally{CanvasRenderingContext2D.prototype.stroke=stroke;}}''')
            assert drawn == ['78','80','82','84'] and kernel.calls==native_calls
            page.context.set_offline(False)
            slider.dispatch_event('pointerup')
            expect(export).to_be_enabled(timeout=30000)
            assert not requests and not errors, (requests,errors)
            browser.close()
    finally:
        launcher.stop_lab()
    print('Five choices, same-frame drag offline, delayed weights, and native compute/export handoff passed.')


if __name__ == '__main__':
    main()

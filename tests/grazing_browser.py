"""Check the actual Colab workbench UI with a recorded native bridge request."""
import json
import math
import os
import sys
import time
from pathlib import Path
from playwright.sync_api import expect,sync_playwright
from colab_ui_bridge_browser import launcher,ProbeKernel

root=Path(__file__).resolve().parents[1]
refs=json.loads((root/'experiments/grazing/validation-fixtures.json').read_text())
p=next(r['p'] for r in refs if r['id'].startswith('confirm-roche'))
x=[i/128-.5 for i in range(129)]
dataset=dict(name='Grazing regression',x_kind='phase',y_kind='flux',x=x,
             y=[1-.002*math.cos(4*math.pi*t) for t in x])
session=dict(schema='phoebe-lab-session-v1',parameters=p,reset_parameters=p,
             dataset=dataset,tidal_phases=129)

class Recorder(ProbeKernel):
    def __init__(self):
        super().__init__()
        self.requests=[]
    def stream(self,job_id,operation,payload):
        self.requests.append(payload['parameters'])
        time.sleep(.4)
        yield from super().stream(job_id,operation,payload)

kernel=Recorder()
server=launcher.start_lab(root/'site',kernel=kernel)
try:
    with sync_playwright() as w:
        browser=w.chromium.launch(executable_path=os.environ.get('PHOEBE_CHROMIUM'),args=[
            '--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--single-process'])
        page=browser.new_page()
        page.add_init_script("window.Worker=class {constructor(){throw Error('Browser worker forbidden')}}")
        errors=[]
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(f'http://127.0.0.1:{server.server_address[1]}/')
        ready=lambda:expect(page.locator('#export-button')).to_be_enabled(timeout=20000)
        ready()
        page.locator('#import-button').click()
        page.locator('#data-file').set_input_files(dict(name='grazing-guide.json',
                    mimeType='application/json',buffer=json.dumps(session).encode()))
        expect(page.locator('#dataset-name')).to_contain_text('Grazing regression')
        ready()
        slider=page.locator('#range-inclination')
        before=float(slider.input_value())
        request_count=len(kernel.requests)
        slider.dispatch_event('pointerdown')
        slider.evaluate("el=>{el.value=Number(el.value)-0.2;el.dispatchEvent(new Event('input'));}")
        expect(page.get_by_text('Red · grazing-eclipse guide',exact=False).first).to_be_visible()
        expect(page.locator('#export-button')).to_be_disabled()
        assert len(kernel.requests)==request_count,'Drag unexpectedly called the native bridge'
        slider.dispatch_event('pointerup')
        ready()
        assert len(kernel.requests)>request_count
        assert abs(kernel.requests[-1]['inclination'] - before + .2)<.051
        assert not errors,errors
        browser.close()
        print('PASS: the Colab UI shows a fuzzy grazing guide while dragging and calls its native bridge on release.')
finally:
    server.shutdown()
    server.server_close()

"""Browser exercise of imported catalog-coordinate guide and native-on-release."""
import json,math,os,sys,time
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from colab_ui_bridge_browser import launcher,ProbeKernel

root=Path(__file__).resolve().parents[1]
p=json.loads(Path(sys.argv[1]).read_text())
x=[i/100-.5 for i in range(101)]
dataset=dict(name='Synthetic pilot preview probe',x_kind='phase',y_kind='flux',x=x,
             y=[1-.025*math.cos(4*math.pi*t) for t in x])
session=dict(schema='phoebe-lab-session-v1',parameters=p,reset_parameters=p,dataset=dataset,tidal_phases=129)
class Recorder(ProbeKernel):
 def __init__(self):
  super().__init__();self.requests=[]
 def stream(self,job_id,operation,payload):
  self.requests.append(payload['parameters'])
  time.sleep(.45)
  yield from super().stream(job_id,operation,payload)

kernel=Recorder()
server=launcher.start_lab(root/'site',kernel=kernel)
try:
 with sync_playwright() as w:
  browser=w.chromium.launch(executable_path=os.environ.get('PHOEBE_CHROMIUM'),
                            args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
  page=browser.new_page()
  page.add_init_script("window.Worker=class {constructor(){throw Error('Browser worker forbidden')}}")
  errors=[];page.on('pageerror',lambda error:errors.append(str(error)))
  page.goto(f'http://127.0.0.1:{server.server_address[1]}/')
  ready=lambda:expect(page.locator('#export-button')).to_be_enabled(timeout=20000)
  ready()
  page.locator('#import-button').click()
  page.locator('#data-file').set_input_files(dict(name='pilot-guide.json',mimeType='application/json',buffer=json.dumps(session).encode()))
  expect(page.locator('#dataset-name')).to_contain_text('Synthetic pilot')
  ready()
  slider=page.locator('#range-inclination');before=float(slider.input_value())
  slider.dispatch_event('pointerdown')
  slider.evaluate("el=>{el.value=Number(el.value)+0.1;el.dispatchEvent(new Event('input'));}")
  label='blackbody guide for a long-period contact trial' if p['contact'] and p['period']>3 else 'approximate blackbody guide'
  expect(page.get_by_text(label,exact=False).first).to_be_visible()
  expect(page.locator('#export-button')).to_be_disabled()
  slider.dispatch_event('pointerup')
  ready()
  assert abs(kernel.requests[-1]['inclination'] - before - .1) < .051
  assert not errors,errors
  browser.close()
  print('PASS: explicit blackbody guide during slider drag, native bridge on release')
finally:
 server.shutdown()
 server.server_close()

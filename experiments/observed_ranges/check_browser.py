"""Verify actual workbench controls, exact requests, and backwards compatibility."""
import os,threading,json,math
from pathlib import Path
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[2]
source=(ROOT/'tests/observation_examples_browser.py').read_text().split('with sync_playwright()',1)[0]
ns={};exec(source,ns)
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=ROOT/'site'))
threading.Thread(target=server.serve_forever,daemon=True).start()
try:
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.getenv('PLAYWRIGHT_CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage'])
  page=browser.new_page(viewport={'width':1500,'height':1100})
  page.add_init_script(ns['FAKE_WORKER'])
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(f'http://127.0.0.1:{server.server_address[1]}/')
  expect(page.locator('#export-button')).to_be_enabled(timeout=30000)
  def val(key,v):
   e=page.locator('#number-'+key);e.fill(str(v));e.press('Tab')
  def req():
   return page.evaluate("window.fakePosts.filter(x=>x.type==='compute').at(-1).payload.parameters")
  def wait_for(k,v):
   page.wait_for_function("([k,v])=>window.fakePosts.filter(x=>x.type==='compute').at(-1)?.payload?.parameters?.[k]===v",arg=[k,v])
  val('primary_mass',2.28);wait_for('primary_mass',2.28)
  val('primary_teff',8600);wait_for('primary_teff',8600)
  val('radius_primary',.064);wait_for('radius_primary',.064)
  expect(page.locator('#number-primary_teff')).to_have_value('8600')
  page.locator('#reset-button').click()
  wait_for('primary_teff',6300)
  page.locator('#example-choice').select_option('observed-sz-her');page.locator('#example-button').click()
  wait_for('donor','secondary')
  period=req()['period'];epoch=req()['epoch']
  page.locator('#geometry-contact').evaluate('e=>e.click()');wait_for('contact',True)
  val('fillout_factor',.60);wait_for('fillout_factor',.60)
  assert req()['period']==period and req()['epoch']==epoch
  page.locator('#reset-button').click();wait_for('contact',False)
  assert req()['donor']=='secondary' and req()['period']==period and req()['epoch']==epoch
  assert not errors,errors
  browser.close()
 print('PASS absolute-scale controls, new radius and fill bounds, example reset and geometry timing preservation')
finally:server.shutdown();server.server_close()

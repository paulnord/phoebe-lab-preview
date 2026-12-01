"""Release check: compact cold detached session, fuzzy preview, native route on release."""
import json,math,os,time
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from colab_ui_bridge_browser import launcher,ProbeKernel

class Recorder(ProbeKernel):
    def __init__(self):
        super().__init__()
        self.requests=[]
    def stream(self,job_id,operation,payload):
        self.requests.append(payload['parameters'])
        time.sleep(.45)
        yield from super().stream(job_id,operation,payload)

root=Path(__file__).resolve().parents[1]
p=dict(contact=False,semidetached=False,donor='secondary',inclination=85.20357,
       radius_primary=.0970656,radius_secondary=.0651305,temperature_ratio=.8106246,
       mass_ratio=.7187863,eccentricity=.0876321,omega=270.10797,period=3.01551968733,
       epoch=169.129722183,distortion=False,irradiation=False,fillout_factor=.2,
       primary_teff=5095,primary_mass=1.0692714)
x=[i/100-.5 for i in range(101)]
d=dict(name='Cool compact detached range check',x_kind='phase',y_kind='flux',
       x=x,y=[1-.14*math.exp(-(t/.031)**2) for t in x])
session=dict(schema='phoebe-lab-session-v1',quality='preview',tidal_phases=129,
             parameters=p,reset_parameters=p,dataset=d)
kernel=Recorder()
server=launcher.start_lab(root/'site',kernel=kernel)
try:
    with sync_playwright() as w:
        browser=w.chromium.launch(executable_path=os.environ.get('PHOEBE_CHROMIUM'),
                                  args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu'])
        page=browser.new_page()
        page.add_init_script("window.Worker=class {constructor(){throw Error('Browser worker forbidden')}}")
        errors=[]
        page.on('pageerror',lambda error:errors.append(str(error)))
        page.goto(f'http://127.0.0.1:{server.server_address[1]}/')
        ready=lambda:expect(page.locator('#export-button')).to_be_enabled(timeout=20000)
        ready()
        page.locator('#import-button').click()
        page.locator('#data-file').set_input_files(dict(name='cold-compact.json',
            mimeType='application/json',buffer=json.dumps(session).encode()))
        expect(page.locator('#dataset-name')).to_contain_text('Cool compact detached')
        ready()
        page.evaluate("""()=>{
            const original=CanvasRenderingContext2D.prototype.stroke;
            CanvasRenderingContext2D.prototype.stroke=function(...args){
                if(this.canvas.id==='light-curve'&&this.strokeStyle==='#c43d3d')
                    window.red={dash:this.getLineDash(),filter:this.filter};
                return original.apply(this,args);
            };
        }""")
        slider=page.locator('#range-inclination')
        slider.dispatch_event('pointerdown')
        slider.evaluate("el=>{el.value=86.2;el.dispatchEvent(new Event('input'));}")
        expect(page.locator('.chart-legend')).to_contain_text('Red · approximate spherical catalog range')
        red=page.evaluate('window.red')
        assert red['dash']==[] and red['filter'].startswith('blur('), red
        expect(page.locator('#export-button')).to_be_disabled()
        slider.dispatch_event('pointerup')
        ready()
        sent=kernel.requests[-1]
        assert sent['inclination']==86.2 and sent['primary_teff']==5095 and not sent['irradiation']
        assert abs(sent['radius_primary']-p['radius_primary'])<1e-9
        assert not errors, errors
        browser.close()
        print('PASS: catalog slider drag is fuzzy red, export waits, native compute preserves saved temperature and radius')
finally:
    server.shutdown()

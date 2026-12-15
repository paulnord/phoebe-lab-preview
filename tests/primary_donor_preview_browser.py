"""Exercise KIC 9164694-like primary-donor settings through the Colab UI."""
import json,math,os,sys,time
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
p=dict(contact=False,semidetached=True,donor='primary',inclination=89.8,
       radius_primary=.30,radius_secondary=.229,temperature_ratio=.82,
       mass_ratio=.24,eccentricity=0,omega=90,period=1.1113642,
       epoch=54954.1862,distortion=False,irradiation=False,fillout_factor=.61,
       primary_teff=6213,primary_mass=.93)
if '--warm' in sys.argv:
    p.update(inclination=90,radius_secondary=.241,temperature_ratio=.775,mass_ratio=.22,primary_mass=.88,primary_teff=8570)
x=[i/100-.5 for i in range(101)]
d=dict(name='KIC 9164694 primary-donor check',x_kind='phase',y_kind='flux',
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
        # The shipped Classic selector prefers the ordinary model here when
        # loaded. Check the original specialist separately with --fallback.
        fallback='--fallback' in sys.argv
        if fallback:
            page.route('**/experiment/ordinary/candidate-*.json.gz',lambda route:route.abort())
        page.goto(f'http://127.0.0.1:{server.server_address[1]}/')
        ready=lambda:expect(page.locator('#export-button')).to_be_enabled(timeout=20000)
        ready()
        page.locator('#import-button').click()
        page.locator('#data-file').set_input_files(dict(name='kic9164694-primary.json',
            mimeType='application/json',buffer=json.dumps(session).encode()))
        expect(page.locator('#dataset-name')).to_contain_text('KIC 9164694')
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
        slider.evaluate("el=>{el.value=87.8;el.dispatchEvent(new Event('input'));}")
        expected=('Red · approximate semi-detached · primary-donor neighborhood' if fallback
                  else 'Red · unvalidated ordinary-binary preview')
        expect(page.locator('.chart-legend')).to_contain_text(expected)
        red=page.evaluate('window.red')
        assert red['dash']==[] and red['filter'].startswith('blur('), red
        expect(page.locator('#export-button')).to_be_disabled()
        slider.dispatch_event('pointerup')
        ready()
        sent=kernel.requests[-1]
        assert sent['inclination']==87.8 and sent['primary_teff']==p['primary_teff'] and not sent['irradiation']
        assert abs(sent['radius_secondary']-p['radius_secondary'])<1e-9
        assert sent['semidetached'] and sent['donor']=='primary'
        assert sent['mass_ratio']==p['mass_ratio'] and sent['primary_mass']==p['primary_mass']
        assert not errors, errors
        browser.close()
        print('PASS: primary-donor slider preview is fuzzy red and release uses the native Colab bridge')
finally:
    server.shutdown()
    server.server_close()

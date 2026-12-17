"""Exercise the inline warning, resolution controls, session roundtrip and exports."""
import json
import os
from pathlib import Path
from playwright.sync_api import expect, sync_playwright
from colab_ui_bridge_browser import ROOT, launcher
from grouped_examples_browser import CatalogProbe


class MeshProbe(CatalogProbe):
    @staticmethod
    def result(payload, fit=False):
        result = CatalogProbe.result(payload, fit)
        result['mesh_target'] = payload.get('mesh_target') or 400
        return result


def main():
    kernel = MeshProbe()
    server = launcher.start_lab(ROOT / 'site', kernel=kernel)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(executable_path=os.environ.get('PHOEBE_CHROMIUM'),
                args=['--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu'])
            page = browser.new_page(viewport={'width': 1340, 'height': 960})
            errors=[]
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            export=page.locator('#export-button')
            warning=page.locator('#mesh-advice')
            action=page.locator('#refine-mesh')
            select=page.locator('#light-mesh')
            phases=page.locator('#tidal-phases')
            expect(export).to_be_enabled(timeout=20000)
            expect(warning).to_be_hidden()
            expect(select).to_have_value('')
            expect(page.locator('#multiband-method')).to_have_value('direct')
            dataset=json.loads((ROOT/'site/example.json').read_text())
            dataset.update(name='Grazing test', synthetic=True, observed_passband='Johnson:V')
            parameters=dict(contact=False,semidetached=False,distortion=True,irradiation=False,
                eccentricity=.1755021227709949,inclination=83.45153110840336,mass_ratio=.6197064324353788,
                omega=58.72411988675594,period=4.173107800572989,primary_mass=1.8079264512101485,
                primary_teff=4894.826840293929,radius_primary=.060240778983064666,epoch=0.,
                radius_secondary=.07625406940983913,temperature_ratio=.7870130599084443,
                model_passband='Johnson:V')
            def load(data):
                page.locator('#import-button').click()
                page.locator('#data-file').set_input_files(dict(name='test.json',mimeType='application/json',
                      buffer=json.dumps(data).encode()))
                expect(page.locator('#import-dialog')).to_be_hidden()
                expect(export).to_be_enabled(timeout=15000)
            def download(button):
                with page.expect_download() as out:
                    page.locator(button).click()
                return json.loads(out.value.path().read_text())
            load(dict(schema='phoebe-lab-session-v1',dataset=dataset,parameters=parameters,
                      quality='preview',tidal_phases=129,mesh_target=1000))
            expect(action).to_have_text('Use 8,000 triangles and 513 phases')
            expect(warning).to_be_visible()
            assert kernel.inputs[-1]['mesh_target']==1000
            assert kernel.inputs[-1]['plot_phases']==129
            slider=page.locator('#range-inclination')
            slider.dispatch_event('pointerdown')
            slider.evaluate("s=>{s.value=83.3;s.dispatchEvent(new Event('input',{bubbles:true}));}")
            expect(page.locator('.chart-legend span:last-child')).to_contain_text('Direct + grazing correction',timeout=12000)
            expect(export).to_be_disabled()
            screenshot=os.environ.get('MESH_SCREENSHOT')
            if screenshot:
                warning.scroll_into_view_if_needed()
                page.screenshot(path=screenshot)
            slider.dispatch_event('pointerup')
            expect(export).to_be_enabled()
            before=len(kernel.inputs)
            action.click()
            expect(warning).to_be_hidden()
            expect(select).to_have_value('8000')
            expect(phases).to_have_value('513')
            expect(export).to_be_enabled()
            assert len(kernel.inputs)==before+1
            assert kernel.inputs[-1]['plot_phases']==513
            assert kernel.inputs[-1]['mesh_target']==8000
            doc=download('#parameter-export-button')
            assert doc['computation']['mesh_target']==doc['computation']['mesh_override']==8000
            session=download('#save-button')
            assert session['mesh_target']==8000 and session['tidal_phases']==513
            page.locator('#compute-settings summary').click()
            select.select_option('4000')
            expect(action).to_have_text('Use 8,000 triangles')
            expect(export).to_be_enabled()
            assert kernel.inputs[-1]['mesh_target']==4000
            select.select_option('16000')
            phases.select_option('129')
            expect(action).to_have_text('Use 513 phases')
            action.click()
            expect(export).to_be_enabled()
            assert kernel.inputs[-1]['mesh_target']==16000
            assert kernel.inputs[-1]['plot_phases']==513
            load(session)
            expect(select).to_have_value('8000')
            expect(warning).to_be_hidden()
            select.select_option('')
            expect(export).to_be_enabled()
            assert kernel.inputs[-1]['mesh_target'] is None
            expect(warning).to_be_visible()
            page.set_viewport_size({'width':390,'height':900})
            assert warning.evaluate('el=>el.scrollWidth<=el.clientWidth+1')
            assert not errors,errors
            browser.close()
    finally:
        launcher.stop_lab()
    print('Passed Direct, live grazing preview, opt-in refinement, independent phases, save, restore and export.')


if __name__ == '__main__':
    main()

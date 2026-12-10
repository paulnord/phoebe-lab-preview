import importlib.util
import json
from pathlib import Path
import subprocess
import numpy as np
import pytest

ROOT=Path(__file__).resolve().parents[1]
def load_engine():
    spec=importlib.util.spec_from_file_location("geometry_test_engine",ROOT/"site/engine/model.py");m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def values(donor):
    return dict(contact=False,semidetached=True,donor=donor,inclination=84.5,mass_ratio=.75,
                radius_primary=.22,radius_secondary=.19,fillout_factor=.25,temperature_ratio=.9,
                period=1.8,epoch=0.,eccentricity=0.,omega=90.,distortion=False,irradiation=False)

def test_geometry_contract():
    m=load_engine();assert m.parameters(values("primary"))["semidetached"]
    with pytest.raises(ValueError,match="Donor"):m.parameters(values("invalid"))
    with pytest.raises(ValueError,match="Choose detached"):m.parameters(dict(values("primary"),contact=True))
    with pytest.raises(ValueError,match="circular"):m.parameters(dict(values("primary"),eccentricity=.02))


def test_wide_free_radius_checks_the_native_lobe():
    m=load_engine()
    p=dict(values("secondary"),mass_ratio=.49)
    assert m.free_lobe_radius(p["mass_ratio"],"secondary")==pytest.approx(.44380706496461597,abs=1e-9)
    m.parameters(dict(p,radius_primary=.44380))
    with pytest.raises(ValueError,match=r"free primary.*0\.4438"):
        m.parameters(dict(p,radius_primary=.44382))
    m.parameters(dict(values("primary"),mass_ratio=1.5,radius_secondary=.38))
    with pytest.raises(ValueError,match="free secondary"):
        m.parameters(dict(values("primary"),mass_ratio=1.5,radius_secondary=.50))
    with pytest.raises(ValueError,match="radius primary must be between"):
        m.parameters(dict(p,mass_ratio=.20,radius_primary=.501))
    with pytest.raises(ValueError,match="radius primary must be between"):
        m.parameters(dict(p,semidetached=False,radius_primary=.4))
    p=m.parameters(dict(p,mass_ratio=.20,radius_primary=.50))
    _,flux=m._raw_model(p,"preview",phases=np.linspace(-.5,.5,17))
    assert np.isfinite(flux).all() and np.ptp(flux)>.05


def test_browser_lobe_matches_phoebe_for_both_donors():
    m=load_engine()
    grid=np.exp(np.linspace(np.log(.14),np.log(1.5),501))
    script="""import {freeLobeRadius} from './site/experiment/preview-confidence.mjs';
    const qs=JSON.parse(process.argv[1]);
    console.log(JSON.stringify(qs.map(q=>['primary','secondary'].map(d=>freeLobeRadius(q,d)))));"""
    result=subprocess.check_output(["node","--input-type=module","-e",script,json.dumps(grid.tolist())],cwd=ROOT)
    exact=[[m.free_lobe_radius(q,d) for d in ("primary","secondary")] for q in grid]
    np.testing.assert_allclose(json.loads(result),exact,rtol=0,atol=6e-10)


@pytest.mark.parametrize("donor,q,radius,target_q,target_r,fit_q,fit_r",[
    ("secondary",.25,.50,.20,.49,True,True),
    ("secondary",.25,.48,.42,.48,True,False),
    ("primary",1.4,.39,.70,.39,True,False),
    ("primary",1.4,.37,1.4,.39,False,True),
])
def test_radius_fit_keeps_every_trial_physical(monkeypatch,donor,q,radius,target_q,target_r,fit_q,fit_r):
    m=load_engine()
    key="radius_primary" if donor=="secondary" else "radius_secondary"
    p=dict(values(donor),mass_ratio=q,**{key:radius})
    phases=np.linspace(-.5,.5,65)

    def light_curve(q,r,phase):
        return 1+.18*q*np.cos(2*np.pi*phase)+.42*r*np.cos(4*np.pi*phase)

    def physical(trial,quality,*,phases):
        assert trial[key]<=.5 and trial[key]<m.free_lobe_radius(trial["mass_ratio"],donor)
        if not fit_r: assert trial[key]==radius
        if not fit_q: assert trial["mass_ratio"]==q
        return phases,light_curve(trial["mass_ratio"],trial[key],phases)

    monkeypatch.setattr(m,"_physical_flux",physical)
    keys=(["mass_ratio"] if fit_q else [])+([key] if fit_r else [])
    data=dict(x=phases,y=light_curve(target_q,target_r,phases),x_kind="phase")
    best,info,_=m._fit_parameters(dict(parameters=p,dataset=data,fit=keys,fit_phases=65))
    m.parameters(best)
    assert info["evaluations"]>1
    assert abs(best["mass_ratio"]-target_q)<=abs(q-target_q)
    if fit_r: assert best[key]==pytest.approx(target_r,abs=.002)

@pytest.mark.parametrize("donor",["primary","secondary"])
def test_native_semi_detached_smoke(donor):
    m=load_engine();phase=np.linspace(-.5,.5,9);x,flux=m._raw_model(m.parameters(values(donor)),"preview",phases=phase)
    np.testing.assert_array_equal(x,phase);assert np.isfinite(flux).all();assert np.ptp(flux)>.02;assert np.median(flux)==pytest.approx(1.)

def test_semi_fit_scope_and_final_grid_are_explicit():
    source=(ROOT/"site/engine/model.py").read_text()
    assert 'free_radius = "radius_secondary" if initial["donor"] == "primary" else "radius_primary"' in source
    assert "progressive_curve(dict(payload, parameters=best, plot_phases=513)" in source

@pytest.mark.parametrize("donor",["primary","secondary"])
def test_native_semi_surface_mesh_has_two_lobed_components(donor):
    m=load_engine();result=m.surface_mesh({"parameters":values(donor),"triangles":300})
    assert result["source"].startswith("native PHOEBE 2.5.4")
    assert result["geometry"]=="semi" and result["donor"]==donor
    assert result["frame"]=="component_local" and len(result["components"])==2
    ratios=result["radius_over_sma"]
    assert set(ratios)=={"primary","secondary"}
    free="secondary" if donor=="primary" else "primary"
    assert ratios[free]==pytest.approx(values(donor)[f"radius_{free}"])
    assert ratios[donor]>0
    for component in result["components"]:
        triangles=np.asarray(component["triangles"])
        assert triangles.ndim==3 and triangles.shape[1:]==(3,3) and np.isfinite(triangles).all()
    donor_index=0 if donor=="primary" else 1
    x=np.asarray(result["components"][donor_index]["triangles"])[...,0]
    assert x.max()>abs(x.min()),"native Roche-lobe donor extends toward L1"

def test_native_contact_surface_is_connected_at_neck_and_cached():
    m=load_engine();p=dict(values("primary"),contact=True,semidetached=False,fillout_factor=.25)
    result=m.surface_mesh({"parameters":p,"triangles":500})
    again=m.surface_mesh({"parameters":p,"triangles":500})
    assert result is again
    assert result["geometry"]=="contact" and result["frame"]=="primary_origin"
    assert all(.1<r<.75 for r in result["radius_over_sma"].values())
    assert set(result["radius_over_sma"])=={"primary","secondary"}
    neck=result["neck"];parts=[np.asarray(c["triangles"]) for c in result["components"]]
    assert .2<neck<.8
    assert parts[0][...,0].max()>=neck-0.06
    assert parts[1][...,0].min()<=neck+0.06
    assert parts[0][...,0].max()>=parts[1][...,0].min(),"native common-envelope halves meet without a detached gap"

def test_native_surface_detail_has_more_real_facets():
    m=load_engine();p=values("primary")
    preview=m.surface_mesh({"parameters":p,"triangles":300})
    high=m.surface_mesh({"parameters":p,"triangles":1500})
    preview_count=sum(len(component["triangles"]) for component in preview["components"])
    high_count=sum(len(component["triangles"]) for component in high["components"])
    assert preview["triangles_actual"]==300 and high["triangles_actual"]==1500
    assert high_count>preview_count

def test_contact_preview_and_high_detail_do_not_collapse_to_same_mesh():
    m=load_engine();p=dict(values("primary"),contact=True,semidetached=False,fillout_factor=.25)
    preview=m.surface_mesh({"parameters":p,"triangles":500})
    high=m.surface_mesh({"parameters":p,"triangles":1500})
    preview_count=sum(len(component["triangles"]) for component in preview["components"])
    high_count=sum(len(component["triangles"]) for component in high["components"])
    assert high["triangles_actual"]>preview["triangles_actual"]
    assert high_count>preview_count

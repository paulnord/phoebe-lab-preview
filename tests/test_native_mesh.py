"""Physical mesh requests must follow the fit, caches, workers and native runs."""
from unittest.mock import patch
from test_model import model, np, unittest


class NativeMeshTest(unittest.TestCase):
    def setUp(self):
        self.payload = dict(parameters=dict(model.DEFAULTS, inclination=83.781),
                            dataset=dict(x=np.linspace(-.42,.42,17), y=np.ones(17)),
                            plot_phases=129)
        self.addCleanup(model._cached_geometry.cache_clear)
        self.addCleanup(model._phase_flux.cache_clear)
        self.addCleanup(setattr,model,'_last_complete',None)

    def test_integer_only_and_presets(self):
        for n in [True, '4000', 1500., 0, -1, 100000000]:
            with self.assertRaisesRegex(ValueError, "mesh"):
                next(model.progressive_curve(dict(self.payload,mesh_target=n)))
        p=model.DEFAULTS
        self.assertEqual([model._mesh_target(x,"preview") for x in
                          (p,dict(p,semidetached=True),dict(p,contact=True),dict(p,hot_atmosphere="blackbody"))],
                         [400,800,800,600])
        self.assertEqual(model._mesh_target(p,"refined"),1500)
        with self.assertRaisesRegex(ValueError,'Ou 5'):
            model._apply_mesh({'_ou5':True},8000)

    def test_serial_worker_and_fit(self):
        seen=[]
        def sample(p,quality,phases=None,**kw):
            n=model._mesh_target(p,quality)
            seen.append(n)
            x=np.asarray(phases) if phases is not None else np.linspace(-.5,.5,81)
            return x,1+np.cos(x*2*np.pi)/n
        def finish(gen):
            item=next(gen)
            while item['type']!='result':
                response=None
                if item['type']=='work':
                    response=[model.worker_flux(dict(item,indices=indices)) for indices in item['groups']]
                item=gen.send(response)
            return item['result']
        with patch.object(model,'_physical_flux',side_effect=sample):
            for n in (1000,4000):
                seen.clear()
                z=model.compute(dict(self.payload,mesh_target=n))
                self.assertEqual(z['mesh_target'],n)
                self.assertEqual(seen,[n])
            for n in (4000,8000):
                seen.clear()
                p=dict(self.payload,mesh_target=n,workers=3,
                       parameters=dict(model.DEFAULTS,distortion=True))
                z=finish(model.progressive_curve(p))
                self.assertEqual(set(seen),{n})
                self.assertNotEqual(z.get('source'),'stored_exact')
                self.assertNotIn('_mesh_target',z['parameters'])
                self.assertEqual(z['mesh_target'],n)
                self.assertEqual(finish(model.progressive_curve(p))['source'],'reused_geometry')
            seen.clear()
            z=finish(model.progressive_fit(dict(self.payload,mesh_target=1500,
                                               fit=['radius_primary'],fit_phases=65)))
            self.assertEqual(set(seen),{1500})
            self.assertEqual(z['fit']['objective_triangles'],1500)
            self.assertEqual(z['mesh_target'],1500)
            self.assertEqual(len(z['phases']),513)

    def test_actual_phoebe_setting(self):
        # Repeating the identical geometry on a finer grid must bypass both caches.
        for n in (1000,4000):
            z=list(model.progressive_curve(dict(self.payload,mesh_target=n)))[-1]['result']
            for star in ('primary','secondary'):
                self.assertEqual(model._bundle.get_value('ntriangles',component=star,context='compute'),n)
            self.assertEqual(z['mesh_target'],n)
            self.assertTrue(np.isfinite(z['model']).all())
            self.assertNotEqual(z.get('source'),'reused_geometry')

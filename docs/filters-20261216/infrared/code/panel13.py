from common import *
import base64,subprocess,sys,concurrent.futures as cf,shlex,time
hosts=['cabbage','boole','ada','somerville']
BANDS=read('freeze.json')['bands'][int(os.environ.get('REUSE_TEST_V','0')):]
def run(g,host,base='pilot'):
    path=Path(base)/(host+'-'+g['group_id'] if base=='pilot' else g['group_id'])
    folder=Path(os.environ['NATIVE_ROOT'])
    py='/home/pnord/phoebe-corpus-compute/v1.1.0/runtime/.venv/bin/python' if host=='somerville' else os.environ['PY']
    args=['nice','-n','9',py,'-B',str(folder/('software/joint.py' if os.environ.get('REUSE_TEST_V')=='1' else 'software/blind.py')),g['regime']]
    if host!='cabbage': args=['ssh','-T','-o','BatchMode=yes','-o','ConnectTimeout=12','-o','ServerAliveInterval=20','-o','ServerAliveCountMax=3',host,shlex.join(args)]
    env={k:v for k,v in os.environ.items() if k!='PYTHONPATH'}
    env['HOME']='/home/pnord'
    g=dict(g,passbands=BANDS)
    with path.with_suffix('.log').open('a') as err:
        out=subprocess.run(args,input=json.dumps(g)+'\n',stdout=subprocess.PIPE,stderr=err,text=True,timeout=1200,check=True,env=env)
    r,=[json.loads(line[6:]) for line in out.stdout.splitlines() if line.startswith('PANEL ')]
    assert r['group_id']==g['group_id']
    if r['ok']:
        payload=base64.b64decode(r.pop('payload'),validate=True)
        with np.load(io.BytesIO(payload)) as z:
            meta=json.loads(z['metadata'].item())
            a=z['flux_native_W_m2']
            assert a.shape==(len(BANDS),512) and np.all(np.isfinite(a)&(a>0)) and np.array_equal(z['phase'],GRID)
            assert np.array_equal(np.median(a,axis=1),z['normalization_native_W_m2'])
            assert meta['passbands']==BANDS and meta['group_id']==g['group_id'] and meta['partition']==g['partition']
            assert meta['driver_parameters']==g['members'][0]['parameters'] and meta['neighborhood_id']==g['neighborhood_id']
            assert meta['phoebe_version']=='2.5.4' and len(meta['table_sha256'])==len(read('freeze.json')['bands'])+1
        path.with_suffix('.tmp').write_bytes(payload);path.with_suffix('.tmp').replace(path.with_suffix('.npz'))
        r['checksum']=hashlib.sha256(payload).hexdigest()
    r.update(stratum=g.get('stratum',g['region']),host=host,neighborhood=g['neighborhood_id'])
    dump(path.with_suffix('.json'),r)
    return r

"""Package the test harness with all selection code before freezing any models."""
import os,shutil,sys
from pathlib import Path
a=Path(os.environ['A'])
d=Path(os.environ['D'])
assert not Path('freeze.json').exists()
for name in ['scripts','blind','results']: Path(name).mkdir(exist_ok=True)
for name in ['design.json','design.jsonl.gz']:
    shutil.copy(a/'heldout'/name,name)
shutil.copy(a/'protocol.md','.')
for s in ['build_wave.py','join_wave.py','train_wave.py','setup_test.py','classic_test.py','assess_wave.py','score_wave.py']:
    shutil.copy(a/'code'/s,'scripts')
s=(d/'panel13.py').read_text().split('def pilot(')[0]
s=s.replace("read('joined/pins.json')['bands']",'''read('freeze.json')['bands'][int(os.environ.get('REUSE_TEST_V','0')):]''')
s=s.replace("folder=Path('/home/pnord/phoebe-corpus-compute/direct13-20261215') if host!='cabbage' else Path.cwd()/'worker'", "folder=Path(os.environ['NATIVE_ROOT'])")
s=s.replace('(13,512)','(len(BANDS),512)').replace(')==14',")==len(read('freeze.json')['bands'])+1")
s=s.replace("str(folder/'software/blind.py')","str(folder/('software/joint.py' if os.environ.get('REUSE_TEST_V')=='1' else 'software/blind.py'))")
Path('code/panel13.py').write_text(s)
s=(d/'generate.py').read_text().replace('free=[h for _ in range(21) for h in hosts]',"""caps=read('capacity.json')
    free=[h for i in range(max(s['workers'] for s in caps.values())) for h in hosts if i<caps[h]['workers']]""")
s=s.replace("if turns<84","if turns<sum(s['workers'] for s in caps.values())").replace('13-band','native').replace("'failed_band','checksum'","'failed_band','detail','cause','host','checksum'")
s=s.replace("except (subprocess.SubprocessError,OSError,ValueError)","except (subprocess.SubprocessError,OSError,ValueError,AssertionError)")
Path('code/generate.py').write_text(s)

if Path.cwd().name=='infrared':
    shutil.copy(a/'code/generate_matched.py','code')
    shutil.copy(a/'infrared-protocol.md','.')

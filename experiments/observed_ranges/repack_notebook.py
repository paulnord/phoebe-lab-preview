"""Pin a tested Fit and Timing notebook to its merged asset revision."""
import ast,json,re,sys
from pathlib import Path
if len(sys.argv)!=3 or not re.fullmatch(r'[0-9a-f]{40}',sys.argv[1]):
 raise SystemExit('usage: repack_notebook.py RUNTIME_COMMIT OUTPUT')
root=Path(__file__).resolve().parents[2]
doc=json.loads((root/'notebooks/PHOEBE-Lab-Fit-and-Timing.ipynb').read_text())
a=''.join(doc['cells'][2]['source'])
a,n=re.subn(r'SOURCE_REVISION = "[0-9a-f]{40}"',f'SOURCE_REVISION = "{sys.argv[1]}"',a,count=1)
assert n==1
doc['cells'][2]['source']=a.splitlines(keepends=True)
b=''.join(doc['cells'][3]['source'])
a=next(n for n in ast.parse(b).body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='_REVIEW_FILES')
lines=b.splitlines(keepends=True)
assert a.lineno==a.end_lineno
lines[a.lineno-1]= '_REVIEW_FILES = {}  # UI, range models, and timing fixes are in the pinned site.\n'
b=''.join(lines).replace('Launch the contact-range and timing review build','Launch the expanded-range Fit and Timing preview')
doc['cells'][3]['source']=b.splitlines(keepends=True)
doc['metadata']['colab']['name']='PHOEBE Lab · Expanded Binary Ranges.ipynb'
doc['cells'][0]['source']=['# PHOEBE Lab: Fit and Timing preview\n','\n',
 'This workbench offers instant, display-only previews where validated, with exact native PHOEBE on release. It keeps file-specific Reset and Fit inclination only. The Stellar scale section accepts a measured primary mass or temperature, which are held fixed during fitting. Wider preview ranges are reported in the linked repository documentation.\n','\n','Choose **Runtime → Run all** in a fresh Colab session.\n']
for c in doc['cells']:
 if c['cell_type']=='code':
  compile(''.join(c['source']),'<notebook cell>','exec');c['outputs']=[];c['execution_count']=None
Path(sys.argv[2]).write_text(json.dumps(doc,indent=1,ensure_ascii=False)+'\n')

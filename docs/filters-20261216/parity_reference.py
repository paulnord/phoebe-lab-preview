"""Extract the predicted panel from frozen candidates, with the release guard already applied."""
from assess_wave import *
from common import *
def run():
    guard={r['family']:r['include']=='True' for r in csv.DictReader(open('scores/family-checks.csv'))}
    controls=read('joined/blind/lookup.json')
    out=Path('parity')
    out.mkdir(exist_ok=True)
    for fam in GROUPS:
        d=load('blind',fam)
        d['p']=[controls[k] for k in d['ids']]
        if fam in HOT:thermal.basis(d)
        scores={}
        for b,band in enumerate(BANDS[1:],1):
            with np.load(BASE/model_name(fam,band)) as m:
                for method in ['direct','corrected']:
                    y=candidate(d,b,fam) if method=='direct' and guard[fam] else prediction(m,d['x'],d['prior'],d['classic'],method)
                    scores[method+str(b)]=y
        dump(out/(fam+'.json'),d['p'])
        np.savez(out/(fam+'.npz'),ids=d['ids'],**scores)
    dump(out/'bands.json',BANDS[1:])
if __name__=='__main__':run()

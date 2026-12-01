"""Aggregate the catalog admission audit without distributing individual fitted rows."""
import argparse,collections,csv,json,subprocess
from pathlib import Path
from design import eligible
def main():
 a=argparse.ArgumentParser();a.add_argument('dir',type=Path);args=a.parse_args()
 path=args.dir; raw=(path/'catalog.json').read_text(); rows=json.loads(raw)
 old={r['id']:r for r in json.loads((path/'baseline.json').read_text())}
 new={r['id']:r for r in json.loads(subprocess.check_output(['node',str(Path(__file__).with_name('coverage.mjs')),
          str(path/'catalog.json'),str(path/'cabbage-range-model.json.gz')],text=True))}
 out={};table=[]
 for mode in ['detached','contact','semi_secondary']:
  cases=[r for r in rows if r['mode']==mode]
  o=collections.Counter();f=collections.Counter();miss=collections.Counter()
  for r in cases:
   p=r['p']; e=old[r['id']]; b=new[r['id']]
   limits=set(e['blocking']); relaxed=all(k in ('temperature_ratio','radius_primary','radius_secondary')
      and p[k]>={'radius_primary':.015,'radius_secondary':.015,'temperature_ratio':.40}[k]
      and p[k]<={'radius_primary':.32,'radius_secondary':.29,'temperature_ratio':1.40}[k] for k in limits)
   before=bool(not limits and not e['physical'] and e['kind'] and not e['omitted'])
   after=bool((not limits or relaxed) and not e['physical'] and (e['kind'] and not e['omitted'] or b['red']))
   table.append(dict(ephemeris=r['id'],kic=r['kic'],mode=mode,
    old_preview=before,updated_preview=after,expanded_preview_added=after and not before,
    still_blocked_by_controls=not relaxed,old_slider_exclusions=' '.join(sorted(limits)),
    original_preview=e['kind'] or '',catalog_model_status=b['reason'],
    detached_spherical_fallback=b['spherical'] and relaxed,
    poor_observational_fit=r['poor'],beats_fourier_holdout=r['fourier'],
    mass_scale=r['scale'],q_assumed=r['q_assumed'],i_deg=p['inclination'],period_days=p['period'],
    mass_ratio=p['mass_ratio'],primary_teff_K=p['primary_teff'],secondary_teff_K=p['primary_teff']*p['temperature_ratio'],
    temperature_ratio=p['temperature_ratio'],radius_primary_over_a=p['radius_primary'],radius_secondary_over_a=p['radius_secondary']))
   o.update({'selected':1,'before':before,'after':after,'controls_previously_excluded':bool(limits),
             'expanded_preview_added':after and not before,'geometry_guard':bool(e['physical']),
             'outside_controls_after':not relaxed, 'domain':eligible(r),'spherical_red':b['spherical'] and relaxed})
   f.update(limits)
   if not after:
    if p['inclination']<40:miss.update(['inclination_under_40'])
    if p['period']>3:miss.update(['period_over_3d'])
    if p['temperature_ratio']<.5 or p['temperature_ratio']>1.14:miss.update(['temperature_ratio_outside_old'])
    if not eligible(r):miss.update(['outside_new_design'])
  out[mode]={**o,'old_slider_exclusions_by_parameter':dict(f),'remaining_blank_overlapping_categories':dict(miss)}
 with (path/'PHOEBE_Cabbage_Preview_Coverage.csv').open('w',newline='') as file:
  writer=csv.DictWriter(file,fieldnames=list(table[0]));writer.writeheader();writer.writerows(table)
 (path/'coverage.json').write_text(json.dumps(out,indent=2)+'\n')
 print(json.dumps(out,indent=2))
if __name__=='__main__':main()

import {hasObservedStarter} from './observed-starters.mjs';
/* Keep loader keys independent of labels, categories, and repeated target IDs. */
import {MODEL_BANDS,bandLabel} from './passband.mjs';

const compare='Compare filters';
export const filterExamples=new Map();

// One compact file shares the binary and the phase samples across all filters.
export async function preloadFilterExamples(select) {
  const response=await fetch(new URL('../examples/filter-comparison.json',import.meta.url));
  if(!response.ok)throw Error('Filter comparison returned '+response.status);
  const {curves,phase,truth,phoebe,ntriangles}=await response.json();
  const group=document.createElement('optgroup');
  group.label=compare;
  const ordered=[...MODEL_BANDS].sort((a,b)=>curves[a].wavelength_nm-curves[b].wavelength_nm);
  for(const band of ordered){
    const {wavelength_nm,flux,table_sha256}=curves[band];
    const key='filter-'+band.toLowerCase().replace(':','-'), label=bandLabel(band);
    filterExamples.set(key,{
      name:'Simulated binary · '+label, synthetic:true, x_kind:'phase', y_kind:'flux',
      x:phase, y:flux, observed_passband:band, native_passband:band, truth,
      description:wavelength_nm+' nm · same detached binary in every filter · no added noise',
      comments:'The cooler star contributes more of the light at longer wavelengths. Compare the secondary eclipse near phase 0.5 in Johnson U and Johnson J.',
      provenance:{phoebe,ntriangles,truth,wavelength_nm,table_sha256:{[band]:table_sha256},
        notes:'Instantaneous PHOEBE samples, normalized by the median flux in this filter. All filters use the same orbital phases and stellar parameters. The live model uses the selected mesh resolution.'},
    });
    group.append(new Option(label,key));
  }
  select.append(group);
}

const observed={
  'examples/observed-abcas-tess-s18.json':['Semi-detached', 'AB Cassiopeiae', 'TESS Sector 18', 'TESS SAP photometry · every fourth retained sample · observations only'],
  'examples/observed-j0154-sdss-z.json':['Detached', '2MASS J01542930+0053266', 'SDSS z', 'SDSS Stripe 82 photometry · observations only'],
  'examples/observed-j0154-sdss-i.json':['Detached', '2MASS J01542930+0053266', 'SDSS i', 'SDSS Stripe 82 photometry · observations only'],
  'examples/observed-j0154-sdss-r.json':['Detached', '2MASS J01542930+0053266', 'SDSS r', 'SDSS Stripe 82 photometry · observations only'],
  'examples/observed-j0154-sdss-g.json':['Detached', '2MASS J01542930+0053266', 'SDSS g', 'SDSS Stripe 82 photometry · observations only'],
  'examples/observed-j0016-sdss-z.json':['Contact', 'SDSS J001641.03−000925.2', 'SDSS z', 'SDSS Stripe 82 photometry · observations only'],
  'examples/observed-j0016-sdss-i.json':['Contact', 'SDSS J001641.03−000925.2', 'SDSS i', 'SDSS Stripe 82 photometry · observations only'],
  'examples/observed-j0016-sdss-r.json':['Contact', 'SDSS J001641.03−000925.2', 'SDSS r', 'SDSS Stripe 82 photometry · observations only'],
  'examples/observed-j0016-sdss-g.json':['Contact', 'SDSS J001641.03−000925.2', 'SDSS g', 'SDSS Stripe 82 photometry · observations only'],
  'examples/observed-j0016-sdss-u.json':['Contact', 'SDSS J001641.03−000925.2', 'SDSS u', 'SDSS Stripe 82 photometry · observations only'],
  'examples/observed-kw-per-johnson-v.json':['Near-contact', 'KW Per', 'Johnson V', 'Published phase photometry · observations only'],
  'examples/observed-kw-per-johnson-b.json':['Near-contact', 'KW Per', 'Johnson B', 'Published phase photometry · observations only'],
  'examples/observed-kw-per-johnson-u.json':['Near-contact', 'KW Per', 'Johnson U', 'Published phase photometry · observations only'],
  'observed-v1128-tau-r':['Contact', 'V1128 Tau', 'Cousins R', 'Published photometry'],
  'observed-v1128-tau-b':['Contact', 'V1128 Tau', 'Johnson B', 'Published photometry'],
  'examples/observed-as-eri-tess-s4.json':['Semi-detached','AS Eridani','TESS Sector 4','MAST SPOC photometry · observations only'],
  'examples/observed-j0154-2mass-k.json':['Detached','2MASS J01542930+0053266','2MASS Ks','IRSA calibration time series · observations only'],
  'examples/observed-j0154-2mass-h.json':['Detached','2MASS J01542930+0053266','2MASS H','IRSA calibration time series · observations only'],
  'examples/observed-j0154-2mass-j.json':['Detached','2MASS J01542930+0053266','2MASS J','IRSA calibration time series · observations only'],
  'examples/kepler-4544587.json':['Detached','Kepler · KIC 4544587','Kepler · Folded','29.4 min cadence · RVs'],
  'examples/kepler-4544587-time.json':['Detached','Kepler · KIC 4544587','Kepler · Unfolded','29.4 min cadence · RVs'],
  'kepler-tuned':['Detached','Kepler · KIC 4544587','Kepler · Tuned starting model','29.4 min cadence · RVs'],
  'observed-sz-her':['Semi-detached','SZ Herculis','Johnson V','Published photometry · secondary fills its lobe'],
  'observed-v1128-tau':['Contact','V1128 Tau','Johnson V','Published photometry'],
  'examples/observed-v2612-oph.json':['Contact','V2612 Oph','Johnson V','Published photometry · RVs'],
  'examples/observed-v693-cas-tess.json':['Contact','V693 Cas','TESS','Published photometry'],
};
const hotNames={
  m31:'M 3-1',th315:'Th 3-15',phr1040:'PHR J1040−5417',g2837:'PN G283.7−05.1',abell46:'Abell 46 / V477 Lyr',
  abell63:'Abell 63 / UU Sge',ou5:'Ou 5',hen211:'Hen 2-11',hen2155:'Hen 2-155',
};
const hotOrder=Object.keys(hotNames);
const geometry='Geometry', binaries='Observed binaries', simulated='Simulated examples', hot='Hot compact binaries';
const sections=[binaries,simulated];
const categories={ [binaries]:['Detached','Semi-detached','Contact',hot,'Near-contact','Unclassified'],[simulated]:[geometry,compare] };
const geometryDemos={
  'examples/demo-semi-primary.json':['Semi-detached','Primary fills its Roche lobe'],
  'examples/demo-semi-secondary.json':['Semi-detached','Secondary fills its Roche lobe'],
  'examples/demo-contact.json':['Contact','Shared envelope'],
  'examples/demo-contact-unequal.json':['Contact','Unequal masses (q = 0.50)'],
};

export function exampleEntry(option) {
  const withTrialLabel=detail=>hasObservedStarter(option.value)
    ? detail.replace(/observations only/i,'editable trial model (non-V in Colab)') : detail;
  const key=option.value,label=option.textContent;
  const demo=filterExamples.get(key);
  if(demo)return {section:simulated,category:compare,group:'',key,label,demo};
  if(option.dataset.szHerBand)return {section:binaries,category:'Semi-detached',group:'SZ Herculis',key,
    label:option.dataset.szHerBand,detail:'Published photometry · semi-detached · secondary fills its lobe'};
  if(geometryDemos[key]){
    const [group,title]=geometryDemos[key];
    return {section:simulated,category:geometry,group,key,label:title,detail:'Simulated Johnson V'};
  }
  if(observed[key]){
    const [category,group,title,detail]=observed[key];
    return {section:binaries,category,group,key,label:title,detail:withTrialLabel(detail)};
  }
  if(option.parentElement?.id==='hot-example-group'){
    // Keep these regression fixtures in the loader for existing links, not in the menu.
    if(key.startsWith('examples/hot-synthetic-'))return null;
    const target=option.dataset.target || (key.includes('m31')?'m31':'g2837');
    const group=hotNames[target]||target;
    let title=label.split(' · ').slice(1).join(' · ')||label;
    let detail=option.dataset.detail || 'Observations only';
    if(target==='m31'){
      title='Hβ continuum + primary RVs';
      detail='Johnson V model proxy';
    }else if(key==='examples/observed-g2837.json' || key==='hot-g2837-preview'){
      detail='Published Johnson V photometry · RVs';
    }else if(/hot-atlas-abell(46|63)-V\.json$/.test(key)){
      detail='Ground-based V observations · Johnson V model proxy';
      title='JKT V';
    }
    return {section:binaries,category:hot,group,key,label:title,detail:withTrialLabel(detail)};
  }
  return {section:simulated,category:geometry,group:'Detached demos',key,label,detail:'Simulated Johnson V'};
}

export function bindExamplesPicker(loadExample) {
  const id=name=>document.getElementById(name);
  const dialog=id('examples-dialog'), launch=id('browse-examples'), select=id('example-choice');
  const groups=id('examples-groups'), load=id('example-button'), selection=id('examples-selection');
  let pending=null;
  const element=(tag,text,parent)=>{
    const node=document.createElement(tag);
    if(text!==null)node.textContent=text;
    parent.append(node);return node;
  };
  function choose(entry){
    pending=entry;
    selection.textContent=entry.group && entry.group!==entry.label ? entry.group+' · '+entry.label : entry.label;
  }
  function disclosure(parent,title){
    const part=element('details',null,parent);
    element('summary',title,part);
    return part;
  }
  function filterRow(parent,entry,radio){
    const row=element('span',null,parent);
    row.className='filter-row';
    if(!entry){
      for(const text of ['Filter','Wavelength','One orbit','Primary','Secondary'])element('span',text,row);
      return;
    }
    const {y,provenance}=entry.demo;
    const wave=provenance.wavelength_nm+' nm';
    const depth=flux=>((1-flux)*100).toFixed(1)+'%';
    const primary=depth(y[y.length/2]), secondary=depth(y[0]);
    radio.setAttribute('aria-label',entry.label+', '+wave+', primary eclipse '+primary+', secondary eclipse '+secondary);
    element('strong',entry.label,row);
    element('span',wave,row);
    // Start at phase -0.25 to keep each eclipse intact, with a common flux scale.
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox','0 0 128 24');
    svg.setAttribute('aria-hidden','true');
    const line=document.createElementNS(svg.namespaceURI,'polyline');
    const points=y.map((_,i)=>[
      (128*i/(y.length-1)).toFixed(2),
      (2+26*(1-y[(i+y.length/4)%y.length])).toFixed(2)
    ].join(','));
    line.setAttribute('points',points.join(' '));
    svg.append(line);row.append(svg);
    element('span',primary,row);
    element('span',secondary,row);
  }
  function render(){
    groups.replaceChildren();
    const entries=Array.from(select.options)
      .filter(option=>!option.disabled&&!option.parentElement.hidden&&!option.parentElement.disabled)
      .map(exampleEntry).filter(Boolean);
    const added=new Map();
    for(const section of sections){
      const sectionEntries=entries.filter(entry=>entry.section===section);
      if(!sectionEntries.length)continue;
      const outer=disclosure(groups,section);outer.className='examples-section';
      const inner=element('div',null,outer);
      for(const category of categories[section]){
      const members=sectionEntries.filter(entry=>entry.category===category);
      if(!members.length)continue;
      const collection=disclosure(inner,category);
      const body=element('div',null,collection);
      const names=[...new Set(members.map(entry=>entry.group))];
      if(category===compare){
        collection.classList.add('filter-comparison');
        element('p','One simulated binary in '+members.length+' filters. Each curve uses the same scale. The percentages show how much light is lost at each eclipse.',body);
        filterRow(body);
      }
      if(category===hot)names.sort((a,b)=>{
        const order=name=>{const i=hotOrder.findIndex(key=>hotNames[key]===name);return i<0?100:i;};
        return order(a)-order(b);
      });
      for(const name of names){
        const subgroup=members.filter(entry=>entry.group===name);
        const nest=Boolean(name);
        const list=element('div',null,nest?disclosure(body,name):body);list.className='examples-choices';
        for(const entry of subgroup){
          const label=element('label',null,list);label.className='example-card';
          const radio=element('input',null,label);
          Object.assign(radio,{type:'radio',name:'example-pending',value:entry.key});
          if(entry.demo)filterRow(label,entry,radio);
          else{
            const copy=element('span',null,label);
            element('strong',name&&!nest?name+' · '+entry.label:entry.label,copy);
            element('small',entry.detail,copy);
          }
          radio.addEventListener('change',()=>choose(entry));
          added.set(entry.key,{radio,entry});
        }
      }
    }
    }
    const current=added.get(select.value)??added.values().next().value;
    if(!current)return;
    current.radio.checked=true;choose(current.entry);
    for(let node=current.radio.parentElement;node!==groups;node=node.parentElement)
      if(node.tagName==='DETAILS')node.open=true;
  }
  launch.addEventListener('click',()=>{
    render();
    dialog.showModal();
    id('examples-close').focus();
  });
  id('examples-close').addEventListener('click',()=>dialog.close());
  dialog.addEventListener('close',()=>{if(launch.getClientRects().length&&!launch.disabled)launch.focus();});
  load.addEventListener('click',()=>{
    if(!pending || select.disabled)return;
    select.value=pending.key;
    dialog.close();
    loadExample();
  });
}

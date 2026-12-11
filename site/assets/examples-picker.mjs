/* Keep loader keys independent of labels, categories, and repeated target IDs. */
const observed={
  'examples/kepler-4544587.json':['Kepler · KIC 4544587','Folded','Kepler photometry · RVs · Johnson V model proxy'],
  'examples/kepler-4544587-time.json':['Kepler · KIC 4544587','Unfolded','Kepler photometry · RVs · Johnson V model proxy'],
  'kepler-tuned':['Kepler · KIC 4544587','Tuned starting model','Kepler photometry · RVs · Johnson V model proxy'],
  'observed-sz-her':['Ground-based Johnson V','SZ Her','Semi-detached · secondary fills its lobe'],
  'observed-v1128-tau':['Ground-based Johnson V','V1128 Tau','Contact'],
  'examples/observed-v2612-oph.json':['Ground-based Johnson V','V2612 Oph','Contact · RVs'],
  'examples/observed-v693-cas-tess.json':['TESS','V693 Cas','Contact · TESS photometry · Johnson V model proxy'],
};
const hotNames={
  m31:'M 3-1',th315:'Th 3-15',phr1040:'PHR J1040−5417',g2837:'PN G283.7−05.1',abell46:'Abell 46 / V477 Lyr',
  abell63:'Abell 63 / UU Sge',ou5:'Ou 5',hen211:'Hen 2-11',hen2155:'Hen 2-155',
};
const hotOrder=Object.keys(hotNames);
const sections=['Geometry demos','Observed binaries','Hot compact binaries'];
const geometryDemos={
  'examples/demo-semi-primary.json':['Semi-detached','Primary fills its Roche lobe'],
  'examples/demo-semi-secondary.json':['Semi-detached','Secondary fills its Roche lobe'],
  'examples/demo-contact.json':['Contact','Shared envelope'],
  'examples/demo-contact-unequal.json':['Contact','Unequal masses (q = 0.50)'],
};

export function exampleEntry(option) {
  const key=option.value,label=option.textContent;
  if(geometryDemos[key]){
    const [group,title]=geometryDemos[key];
    return {section:sections[0],group,key,label:title,detail:'Simulated Johnson V'};
  }
  if(observed[key]){
    const [group,title,detail]=observed[key];
    return {section:sections[1],group,key,label:title,detail};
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
    return {section:sections[2],group,key,label:title,detail};
  }
  return {section:sections[0],group:'Detached',key,label,detail:'Simulated Johnson V'};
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
  function render(){
    groups.replaceChildren();
    const entries=Array.from(select.options)
      .filter(option=>!option.disabled&&!option.parentElement.hidden&&!option.parentElement.disabled)
      .map(exampleEntry).filter(Boolean);
    const added=new Map();
    for(const section of sections){
      const members=entries.filter(entry=>entry.section===section);
      if(!members.length)continue;
      const collection=disclosure(groups,section);collection.className='examples-section';
      const body=element('div',null,collection);
      const names=[...new Set(members.map(entry=>entry.group))];
      if(section===sections[2])names.sort((a,b)=>{
        const order=name=>{const i=hotOrder.findIndex(key=>hotNames[key]===name);return i<0?100:i;};
        return order(a)-order(b);
      });
      for(const name of names){
        const subgroup=members.filter(entry=>entry.group===name);
        const nest=name&&(section!==sections[2]||subgroup.length>1);
        const list=element('div',null,nest?disclosure(body,name):body);list.className='examples-choices';
        for(const entry of subgroup){
          const label=element('label',null,list);label.className='example-card';
          const radio=element('input',null,label);
          Object.assign(radio,{type:'radio',name:'example-pending',value:entry.key});
          const copy=element('span',null,label);
          element('strong',name&&!nest?name+' · '+entry.label:entry.label,copy);
          element('small',entry.detail,copy);
          radio.addEventListener('change',()=>choose(entry));
          added.set(entry.key,{radio,entry});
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

const $ = id=>document.getElementById(id);
const el=(tag,text)=>{const e=document.createElement(tag);if(text!=null)e.textContent=text;return e;};
const finite=Number.isFinite;
const pretty=v=>finite(v)?Number(v.toPrecision(5)).toString():'—';
const limits={min:8,max:5000,additional:5};
export function lightSettings(exposure,dilution) {
  if(!finite(exposure)||exposure<0)throw Error('Exposure time must be a nonnegative number of seconds.');
  if(!finite(dilution)||dilution<0||dilution>=100)throw Error('Third light must be between 0% and less than 100%.');
  return {integration_seconds:exposure,third_light_fraction:dilution/100};
}
export function readLightCurve(parsed,{name,xKind,yKind,passband,exposure,dilution,constantSigma,epoch,period}) {
  const norm=s=>s.toLowerCase().replace(/[^a-z0-9]/g,'');
  const headers=parsed.headers.map(norm);
  const index=names=>headers.findIndex(s=>names.includes(s));
  const xi=index([xKind,'x','column1',...(xKind==='time'?['jd','bjd','hjd','mjd','bjdtdb']:[])]);
  const yi=index([yKind,'y','column2',...(yKind==='magnitude'?['mag']:['relativeflux','normalizedflux'])]);
  const si=index(['sigma','error','err','uncertainty','fluxerr','magerr','column3']);
  const ei=index(['exposureseconds','integrationseconds','exposures','exptime']);
  if(xi<0 || yi<0)throw Error('Use a time or phase column and a flux or magnitude column. For a headerless file, use x, brightness, and optional uncertainty in that order.');
  if(parsed.rows.length<limits.min||parsed.rows.length>limits.max)throw Error('Use 8 to 5,000 valid observations per light curve.');
  if(!passband)throw Error('Select the observed passband.');
  if(constantSigma!==null&&(!finite(constantSigma)||constantSigma<=0))throw Error('An assumed uncertainty must be greater than zero and use the original brightness units.');
  if(si>=0&&constantSigma!==null)throw Error('Use the file’s uncertainties or a constant matching uncertainty, not both. Remove the constant.');
  if(!(finite(period)&&period>0&&finite(epoch)))throw Error('Set the main orbit period and epoch first.');
  const x=[],y=[],sigma=si>=0||constantSigma!==null?[]:null,exposures=ei>=0?[]:null;
  const read=(row,i)=>{const val=row.cells[i];if(val==null||val===''||!finite(Number(val)))throw Error('Invalid value on row '+row.line+', column '+(i+1)+'.');return Number(val);};
  for(const row of parsed.rows){
    x.push(read(row,xi));y.push(read(row,yi));
    if(yKind==='flux'&&y.at(-1)<=0)throw Error('Flux values must be greater than zero.');
    if(sigma){sigma.push(si>=0?read(row,si):constantSigma);if(!(sigma.at(-1)>0))throw Error('Measurement uncertainties must be greater than zero.');}
    if(exposures){exposures.push(read(row,ei));if(exposures.at(-1)<0)throw Error('Exposure seconds must be nonnegative.');}
  }
  if(exposures&&exposure)throw Error('The file already has exposure_seconds. Leave the constant exposure at zero.');
  return {name,label:name,x,y,sigma,x_kind:xKind,y_kind:yKind,period,epoch,observed_passband:passband,synthetic:false,
    ...lightSettings(exposure,dilution),...(exposures?{exposure_seconds:exposures}:{}),
    ...(constantSigma!==null?{assumed_sigma:constantSigma}:{}),...(parsed.comments?{comments:parsed.comments}:{})};
}
export function rvSeries(data, fallback) {
  if(!data)return [];
  const names=['primary','secondary'];
  return names.flatMap((component,i)=>{
    const rows=data.rows.filter(row=>row[i+1]!=null);
    if(!rows.length)return [];
    let assumed=false;
    const sigma=rows.map(row=>{
      if(row[i+3]>0)return row[i+3];
      if(!(fallback[i]>0))throw Error('The '+component+' velocities need positive errors. Supply err'+(i+1)+' or an assumed uncertainty in km/s.');
      assumed=true;return fallback[i];
    });
    return [{label:data.source??'Radial velocities', component, x_kind:data.axis, x:rows.map(r=>r[0]),
      y:rows.map(r=>r[i+1]),sigma,...(assumed?{assumed_sigma:fallback[i]}:{})}];
  });
}
const formNumber=id=>$(id).value===''?null:$(id).valueAsNumber;
const textLabel=(label,control)=>{const n=el('label',label);n.append(control);return n;};
export function bindJointFit({native,modelBands,bandLabel,parseText,parseVelocity,dataset,params,selectedBand,onVelocityChanged=()=>{}}) {
  const panel=$('joint-inputs'), list=$('joint-data-list'), fitScope=$('joint-fit-scope');
  let extras=[], ownRv=null, baseIdentity=null;
  panel.hidden=!native;
  $('joint-extra-parameters').hidden=!native;
  if(!native)return {sync(){},reset(){},payload(){return {};},setPreset(){},velocityObservations:()=>dataset()?.radial_velocity,replaceVelocitySource(){}};
  const reset=()=>{
    extras=[];ownRv=null;baseIdentity=dataset();$('joint-rv-file').value='';$('joint-lc-file').value='';
    $('joint-use-rv').checked=false; $('joint-lc-sigma').value='';$('joint-base-sigma').value='';
    for(const id of ['joint-rv-sigma1','joint-rv-sigma2','joint-teff-min','joint-teff-max'])$(id).value='';
    $('joint-lc-exposure').value='0';$('joint-lc-dilution').value='0';$('joint-data-error').textContent='';
    for(const box of $('joint-extra-parameters').querySelectorAll('input[type=checkbox]'))box.checked=false;
    sync();
  };
  const velocityObservations=()=>ownRv??dataset()?.radial_velocity;
  const enabledRv=()=> $('joint-use-rv').checked && velocityObservations() || null;
  function sync() {
    const d=dataset(), rv=velocityObservations();
    const timestamped=[d,...extras].some(x=>x?.x_kind==='time')||enabledRv()?.axis==='time';
    for(const [id,disabled] of [['joint-fit-epoch',!timestamped],['joint-fit-mass',!enabledRv()]]){
      $(id).disabled=disabled;if(disabled)$(id).checked=false;
    }
    $('joint-use-rv').disabled=!rv;
    if(!rv)$('joint-use-rv').checked=false;
    $('joint-rv-loaded').textContent=rv?`${rv.source??'Attached velocities'} · ${rv.rows.length} rows · ${rv.axis}`:'No velocity data loaded.';
    $('joint-teff-limits').hidden=!$('joint-fit-teff').checked;
    const phaseWarning=timestamped?'':' The epoch needs at least one time-based series.';
    fitScope.textContent=extras.length||enabledRv()?
      `Fitting ${extras.length+1} light curve${extras.length?'s':''}${enabledRv()?' and radial velocities':''} to one orbit. Each band has its own brightness normalization.`+phaseWarning:
      'By default, this fits the light curve currently on screen.'+phaseWarning;
    $('joint-main-data').textContent=d?`${d.name??'Current observations'} · ${d.observed_passband?bandLabel(d.observed_passband):'filter not specified'} · ${d.x.length} points${d.integration_seconds?' · '+d.integration_seconds+' s exposure':''}${d.exposure_seconds?' · individual exposures':''}${d.third_light_fraction?' · '+pretty(d.third_light_fraction*100)+'% third light':''}`:'No main observations loaded.';
    $('joint-base-sigma-label').hidden=!!d?.sigma;
    if(d?.sigma)$('joint-base-sigma').value='';
    $('joint-add-lc').disabled=extras.length>=limits.additional;
    list.replaceChildren();
    extras.forEach((a,i)=>{
      const li=el('li');const label=el('span',`${a.name} · ${bandLabel(a.observed_passband)} · ${a.x.length} points${a.integration_seconds?' · '+a.integration_seconds+' s exposure':''}${a.exposure_seconds?' · individual exposures':''}${a.third_light_fraction?' · '+pretty(a.third_light_fraction*100)+'% third light':''}`);
      const remove=el('button','Remove');remove.type='button';remove.className='button subtle';remove.setAttribute('aria-label','Remove '+a.name);
      remove.onclick=()=>{extras.splice(i,1);sync();};li.append(label,remove);list.append(li);
    });
  }
  $('joint-lc-passband').replaceChildren(new Option('Choose observed filter',''),...modelBands.map(k=>new Option(bandLabel(k),k)));
  $('joint-fit-teff').addEventListener('change',sync);$('joint-use-rv').addEventListener('change',sync);
  $('joint-add-lc').onclick=async()=>{
    const file=$('joint-lc-file').files[0], base=dataset();
    const out=$('joint-data-error');out.textContent='';
    if(!file){out.textContent='Choose an additional light curve file first.';return;}
    if(file.size>5e6){out.textContent='Choose a file smaller than 5 MB.';return;}
    const fields={name:file.name,xKind:$('joint-lc-x-kind').value,yKind:$('joint-lc-y-kind').value,passband:$('joint-lc-passband').value,
      exposure:formNumber('joint-lc-exposure')??0,dilution:formNumber('joint-lc-dilution')??0,constantSigma:formNumber('joint-lc-sigma'),
      epoch:params().epoch,period:params().period};
    $('joint-add-lc').disabled=true;
    try{
      const item=readLightCurve(parseText(await file.text()),fields);
      if(base!==dataset())return;
      if(extras.length>=limits.additional)throw Error('At most five additional light curves are supported.');
      extras.push(item);$('joint-lc-file').value='';$('joint-lc-sigma').value='';
    }catch(e){if(base===dataset())out.textContent=e.message;}
    finally{sync();}
  };
  $('joint-rv-file').onchange=async(event)=>{
    const file=event.target.files[0], base=dataset();
    $('joint-data-error').textContent='';
    if(!file)return;
    try{
      if(file.size>5e6)throw Error('Choose a file smaller than 5 MB.');
      const rv=parseVelocity((await file.text()).replace(/^\uFEFF/,''),{x_kind:'time'});
      if(base!==dataset()||event.target.files[0]!==file)return;
      ownRv={...rv,source:file.name,use_shared_ephemeris:rv.axis==='time'};$('joint-use-rv').checked=true;sync();onVelocityChanged();
    }catch(e){if(base===dataset())$('joint-data-error').textContent=e.message;}
  };
  function payload(keys){
    if(baseIdentity!==dataset())reset();
    const d=dataset(), p=params(), fitVelocity=enabledRv();
    const optionUsed=keys.some(k=>['primary_teff','primary_mass','epoch'].includes(k));
    if(!extras.length&&!fitVelocity&&!optionUsed&&formNumber('joint-base-sigma')===null&&!d?.third_light_fraction&&!d?.exposure_seconds)return {};
    if(!d.observed_passband||d.observed_passband!==selectedBand())throw Error('Select the actual observed passband for the main light curve before using expanded fit options.');
    const mainSigma=formNumber('joint-base-sigma');
    if(mainSigma!==null&&!(mainSigma>0))throw Error('Assumed uncertainty for the main light curve must be greater than zero.');
    const datasets=[{...d,label:d.name??'Main light curve',
      ...(!d.sigma&&mainSigma!==null?{sigma:d.y.map(()=>mainSigma),assumed_sigma:mainSigma}:{})},...extras];
    const rv=rvSeries(fitVelocity,[formNumber('joint-rv-sigma1'),formNumber('joint-rv-sigma2')]);
    const weighted=datasets.filter(s=>!!s.sigma).length;
    if(rv.length&&weighted!==datasets.length)throw Error('Joint fits with velocities need an uncertainty for every light curve, in the original flux or magnitude units.');
    if(weighted&&weighted!==datasets.length)throw Error('For a multi-band fit, provide uncertainties for all light curves or for none.');
    if(keys.includes('epoch')&&![...datasets,...rv].some(d=>d.x_kind==='time'))throw Error('Fitting epoch requires at least one time-based series.');
    if(keys.includes('primary_mass')&&!rv.length)throw Error('Fitting primary mass requires radial-velocity measurements.');
    const lo=formNumber('joint-teff-min'),hi=formNumber('joint-teff-max');
    if(keys.includes('primary_teff')&&(lo!==null||hi!==null)){
      if(!finite(lo)||!finite(hi)||!(lo<hi)||lo>p.primary_teff||hi<p.primary_teff||lo<3500||hi>25000)
        throw Error('Temperature limits must span the current temperature, be in order, and stay between 3,500 and 25,000 K.');
    }
    return {datasets,rv_datasets:rv,...(keys.includes('primary_teff')&&lo!==null?{primary_teff_bounds:[lo,hi]}:{})};
  }
  function setPreset({extraPhotometry=[],radialVelocity=null}={}) {
    reset();extras=[...extraPhotometry];ownRv=radialVelocity;$('joint-use-rv').checked=!!radialVelocity;sync();onVelocityChanged();
  }
  function replaceVelocitySource(){ownRv=null;$('joint-rv-file').value='';sync();}
  return {sync,reset,payload,setPreset,velocityObservations,replaceVelocitySource};
}
const keyNames={primary_teff:'Primary temperature (K)',primary_mass:'Primary mass (solar masses)',
  epoch:'Primary-eclipse epoch (days)',period:'Orbital period (days)',inclination:'Inclination (degrees)',
  radius_primary:'Primary radius / separation',radius_secondary:'Secondary radius / separation',
  eccentricity:'Eccentricity',omega:'Periastron angle (degrees)',temperature_ratio:'Temperature ratio',
  mass_ratio:'Mass ratio',fillout_factor:'Fill-out factor',systemic_velocity_kms:'Systemic velocity (km/s)'};
export function renderFitSummary(result,bandLabel) {
  const root=$('fit-result-body');root.replaceChildren();
  const fit=result?.fit;if(!fit)return;
  const out=el('p',`Local fit ${fit.converged?'converged':'ended without confirmed convergence'}${finite(fit.reduced_chi2)?' · combined reduced χ² '+pretty(fit.reduced_chi2):''}${finite(fit.systemic_velocity_kms)?' · systemic velocity '+pretty(fit.systemic_velocity_kms)+' km/s':''}.`);
  root.append(out);
  if(finite(fit.reduced_chi2)&&fit.reduced_chi2>5){
    const caution=el('p','The residuals are much larger than the supplied uncertainties. Check the model, exposure settings and input errors. Local fit errors do not capture this mismatch.');
    caution.className='form-error';root.append(caution);
  }
  const photo=Array.isArray(result.photometry)?result.photometry.map(d=>({
    label:[d.label, d.passband&&bandLabel(d.passband)].filter(Boolean).join(' · ')||'Light curve',
    x:d.comparison?.phase, y:d.comparison?.flux,xm:d.phases, ym:d.model,rms:d.comparison?.rms,unit:'relative flux'})):[];
  const velocities=Array.isArray(result.radial_velocity)?result.radial_velocity.map(d=>({
    label:[d.label,d.component].filter(Boolean).join(' · ')||'Radial velocity',
    x:d.phase,y:d.velocity,xm:d.phases,ym:d.model,rms:d.rms,unit:'km/s'})):[];
  const series=[...photo,...velocities];
  if(series.length){
    root.append(el('h3','Fit by dataset'));
    const select=el('select');select.append(...series.map((d,i)=>new Option(d.label,i)));
    const metrics=el('p'), chart=el('div');chart.className='joint-fit-chart';
    const draw=()=>{const d=series[Number(select.value)];metrics.textContent=`${d.x?.length??0} observations · RMS ${pretty(d.rms)} ${d.unit}`;chart.replaceChildren();appendFitChart(chart,d);};
    select.addEventListener('change',draw);root.append(textLabel('Dataset ',select),metrics,chart);draw();
  }
  root.append(el('h3','Parameter uncertainty'));
  const u=fit.uncertainty;
  if(u?.status!=='available'){
    root.append(el('p',u?.reason||'No reliable local uncertainty estimates were returned for this fit.'));
    return;
  }
  const params=u.parameters??[];
  const errors=u.standard_errors??[];
  root.append(el('p','Approximate local standard errors near this fit, not confidence bounds or evidence of a unique solution.'));
  if(u.noise==='residual_scale')root.append(el('p','Error scale estimated from the residuals.'));
  const rows=el('dl');rows.className='joint-fit-errors';
  params.forEach((k,i)=>rows.append(el('dt',keyNames[k]??k),el('dd',finite(errors[i])?'± '+pretty(errors[i]):'Not resolved')));
  root.append(rows);
  if(Array.isArray(u.correlation)&&u.correlation.length===params.length&&params.length>1){
    const fold=el('details'), title=el('summary','Parameter correlations'), wrap=el('div'), table=el('table');
    wrap.className='parameter-table-wrap';const head=el('tr');head.append(el('th','Parameter'),...params.map(k=>el('th',keyNames[k]??k)));table.append(head);
    u.correlation.forEach((r,i)=>{const row=el('tr');row.append(el('th',keyNames[params[i]]??params[i]),...r.map(v=>el('td',pretty(v))));table.append(row);});
    wrap.append(table);fold.append(title,wrap);root.append(fold);
  }
}
function appendFitChart(parent,{label,x,y,xm,ym,unit}) {
  if(![x,y,xm,ym].every(a=>Array.isArray(a)&&a.length)||x.length!==y.length||xm.length!==ym.length)return;
  const width=520,height=190,L=56,R=506,T=14,B=157;
  const lo=Math.min(...y,...ym),hi=Math.max(...y,...ym),pad=Math.max((hi-lo)*.08,1e-8);
  if(!finite(lo)||!finite(hi))return;
  const px=p=>L+(p+.5)*(R-L),py=v=>B-(v-lo+pad)/(hi-lo+2*pad)*(B-T);
  const svg=(tag,attrs={})=>{const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,v);return n;};
  const frame=svg('svg',{viewBox:`0 0 ${width} ${height}`,role:'img','aria-label':label+' observations and fitted model, '+unit+' against orbital phase'});
  frame.append(svg('path',{d:`M${L},${T}V${B}H${R}`,fill:'none',stroke:'currentColor'}));
  const axis=(x,y,label)=>{const t=svg('text',{x,y,fill:'currentColor','font-size':10});t.textContent=label;frame.append(t);};
  for(const p of [-.5,-.25,0,.25,.5])axis(px(p)-9,B+14,String(p));
  axis(7,T+7,pretty(hi));axis(7,B-3,pretty(lo));axis(5,13,unit);axis(237,B+28,'Orbital phase');
  frame.append(svg('path',{d:xm.map((v,i)=>`${i?'L':'M'}${px(v).toFixed(2)},${py(ym[i]).toFixed(2)}`).join(' '),fill:'none',stroke:'#087c83','stroke-width':2}));
  // Display all observations, subsampling densely populated scatter only for the SVG renderer.
  const stride=Math.ceil(x.length/1800);
  for(let i=0;i<x.length;i+=stride)frame.append(svg('circle',{cx:px(x[i]),cy:py(y[i]),r:1.7,fill:'#5543a8',opacity:.55}));
  parent.append(frame,el('small','Purple points: observations. Teal line: fitted model.'));
}

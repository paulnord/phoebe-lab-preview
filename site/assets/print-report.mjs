import {parameterErrorLabel} from './scientific-export.mjs?v=fit-report-errors';
// A report freezes the displayed canvases and their labels. It does not submit a job.
const reportCSS = `
.phoebe-report{font:11pt/1.35 system-ui,sans-serif;color:#20202a;background:white;text-align:left}
.phoebe-report h1{font-size:20pt;line-height:1.15;margin:0 0 .3em;color:#20202a}
.phoebe-report h2{font-size:13pt;margin:.8em 0 .25em;color:#20202a}
.phoebe-report p{margin:.2em 0 .5em}
.phoebe-report figure{margin:.65em 0;break-inside:avoid;page-break-inside:avoid}
.phoebe-report img{display:block;max-width:100%;height:auto;background:white}
.phoebe-report figcaption{font-size:9pt;margin:.15em 0}
.phoebe-report table{width:100%;border-collapse:collapse;font-size:9pt}
.phoebe-report th,.phoebe-report td{padding:.24em .35em;text-align:left;border-bottom:1px solid #bdbdc7;overflow-wrap:anywhere}
.phoebe-report tr{break-inside:avoid}
.phoebe-report thead{display:table-header-group}
.phoebe-report td:nth-child(2){white-space:nowrap}
.phoebe-report .report-warning{border-left:3px solid #8b2738;padding-left:.6em}
.phoebe-report .report-kicker{letter-spacing:.09em;font-size:9pt;text-transform:uppercase}
.phoebe-report .report-swatch{display:inline-block;width:.8em;border-top:3px solid currentColor;margin-right:.3em;vertical-align:middle}
.phoebe-report .report-key{display:inline-block;margin-right:.9em}
.phoebe-report .report-perspectives{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1em;break-inside:avoid}
.phoebe-report .report-perspectives figure{margin:.15em 0}
.phoebe-report .report-perspectives h3{font-size:11pt;margin:.25em 0}
.phoebe-report .report-details-grid{display:grid;grid-template-columns:1fr 1fr;gap:1em}
.phoebe-report .report-details-grid>section{min-width:0}
.phoebe-report .report-page--details{border-top:1px solid #bdbdc7;margin-top:1.2em;padding-top:.6em}
@media screen and (max-width:620px){.phoebe-report .report-details-grid{grid-template-columns:1fr}}
@media print{
 @page{margin:13mm}
 body.phoebe-printing{height:auto!important;overflow:visible!important;background:white!important;margin:0!important}
 body.phoebe-printing > :not(#phoebe-print-copy){display:none!important}
 #phoebe-print-copy{display:block!important}
 .phoebe-report{print-color-adjust:exact;-webkit-print-color-adjust:exact}
 .phoebe-report{font-size:9pt;line-height:1.2}
 .phoebe-report h1{font-size:17pt;margin:0 0 1mm}
 .phoebe-report h2{font-size:10pt;margin:1.7mm 0 .7mm}
 .phoebe-report p{margin:0 0 1mm}
 .phoebe-report figure{margin:1.4mm 0}
 .phoebe-report figcaption,.phoebe-report .report-kicker{font-size:8pt}
 .phoebe-report table{font-size:8pt;line-height:1.15}
 .phoebe-report th,.phoebe-report td{padding:.35mm .65mm}
 .phoebe-report .report-page--details{break-before:page;border:0;margin:0;padding:0}
 .phoebe-report .report-details-grid{gap:4mm}
 .phoebe-report .report-plot img{width:100%;object-fit:contain;object-position:center}
 .phoebe-report .report-page--charts .report-plot img{object-fit:fill}
 .phoebe-report .report-light-curve img{height:99mm}
 .phoebe-report .report-residual-curve img{height:29mm}
 .phoebe-report .report-rv-curve img{height:53mm}
 .phoebe-report .report-time-curve img{max-height:32mm}
 .phoebe-report .report-perspectives{gap:4mm}
 .phoebe-report .report-perspectives h3{font-size:9pt;margin:1mm 0}
 .phoebe-report .report-perspectives img{width:100%;height:41mm;object-fit:contain}

}
`;

const $ = id => document.getElementById(id);
const text = node => node?.textContent?.trim() || '';
const label = id => text($(id));
const visible = node => !!node?.getClientRects().length && !node.closest('[hidden]');
export function bindPrintReport({snapshot,download,toast}) {
  const button=$('print-report-button'),dialog=$('print-report-dialog'),host=$('print-report-content');
  let frozen=null;
  function element(tag,value,parent) {
    const node=document.createElement(tag);
    if(value!=null)node.textContent=value;
    if(parent)parent.append(node);
    return node;
  }
  function legend(source,parent) {
    const keys=[...source||[]].filter(visible);
    if(!keys.length)return;
    const line=element('p',null,parent);
    for(const key of keys){
      const item=element('span',null,line);item.className='report-key';
      const mark=key.querySelector('i');
      if(mark){
        const styles=getComputedStyle(mark);
        const swatch=element('i',null,item);swatch.className='report-swatch';
        swatch.style.color=styles.backgroundColor==='rgba(0, 0, 0, 0)'?styles.borderTopColor:styles.backgroundColor;
        swatch.style.borderTopStyle=styles.borderTopStyle==='dashed'?'dashed':'solid';
      }
      item.append(key.title||text(key));
    }
  }
  function plot(parent,id,title,caption,keys,frozenImage) {
    const canvas=$(id);
    if(!visible(canvas)||!canvas.width||!canvas.height)return;
    const data=frozenImage??canvas.toDataURL('image/png');
    if(data==='data:,')return;
    const fig=element('figure',null,parent);fig.className='report-plot report-'+id;
    element('h2',title,fig);
    legend(keys,fig);
    const img=element('img',null,fig);
    img.alt=canvas.getAttribute('aria-label')||title;img.src=data;
    if(caption)element('figcaption',caption,fig);
  }
  function build(s) {
    const report=element('article');report.className='phoebe-report';
    const meta=s.record.observations, model=s.record.model, compute=s.record.computation;
    element('p','PHOEBE Lab · workbench snapshot',report).className='report-kicker';
    element('h1',meta.name||label('dataset-name'),report);
    const details=[meta.count+' photometry points',meta.time_system].filter(Boolean);
    element('p',details.join(' · '),report);
    element('p',new Date().toISOString()+' · '+s.runtime,report);
    const charts=element('section',null,report);charts.className='report-page--charts';
    if(!s.exact)element('p','Snapshot only; no current exact fit. See model details on page 2.',charts).className='report-warning';
    plot(charts,'light-curve','Light curve','Orbital phase '+s.phaseWindow+' · normalized flux',document.querySelectorAll('.chart-legend > span'),s.phasePlots['light-curve']);
    plot(charts,'residual-curve','Residuals',[label('residual-scale').replace(/^·\s*/,''),label('residual-summary'),visible($('residual-overflow'))?label('residual-overflow'):''].filter(x=>x&&x!=='—').join(' · '),null,s.phasePlots['residual-curve']);
    plot(charts,'rv-curve','Radial velocities',[text(document.querySelector('#rv-panel .chart-toolbar .muted')),label('rv-summary').split(' · ')[0],visible($('rv-gamma-control'))?'Systemic velocity: '+$('rv-gamma').value+' km/s':''].filter(Boolean).join(' · '),document.querySelectorAll('.rv-legend > span'),s.phasePlots['rv-curve']);
    const detailsPage=element('section',null,report);detailsPage.className='report-page--details';
    element('p',(meta.name||label('dataset-name'))+' · orbit and model details',detailsPage).className='report-kicker';
    element('p',label('dataset-description'),detailsPage);
    const sourceLinks=[];
    if(meta.provenance?.paper){
      try{
        const url=new URL(meta.provenance.paper);
        if(/^https?:$/.test(url.protocol))sourceLinks.push(['Photometry source',url.href]);
      }catch{ /* An imported provenance string need not be a URL. */ }
    }
    const src=$('rv-source');
    if(visible(src)&&/^https?:$/.test(src.protocol))sourceLinks.push(['Radial-velocity source',src.href]);
    const rvIdentity=label('rv-summary').split(' · ').slice(1).join(' · ');
    if(sourceLinks.length||rvIdentity){
      const line=element('p',null,detailsPage);
      sourceLinks.forEach(([name,href],i)=>{
        if(i)line.append(' · ');
        element('a',name,line).href=href;
      });
      if(rvIdentity)line.append((sourceLinks.length?' · ':'')+'RV data: '+rvIdentity);
    }
    const availability=element('p',s.record.authority.statement,detailsPage);
    if(!s.exact)availability.className='report-warning';
    for(const note of s.notes)element('p',note,detailsPage).className='report-warning';
    if(visible($('preview-agreement')))element('p',label('preview-agreement'),detailsPage);
    if(visible($('geometry-caution')))element('p',['geometry-caution-title','geometry-caution-detail','geometry-caution-action'].map(label).filter(Boolean).join(' '),detailsPage).className='report-warning';
    element('h2','Orbit perspectives',detailsPage);
    if(s.views.length){
      const perspectives=element('div',null,detailsPage);perspectives.className='report-perspectives';
      for(const view of s.views){
        const figure=element('figure',null,perspectives);
        element('h3',view.title,figure);
        const img=element('img',null,figure);img.alt=view.title;img.src=view.image;
        element('figcaption',view.caption+' · Gold: primary. Purple: secondary.',figure);
      }
    }else element('p','No geometry preview for these settings.',detailsPage);
    const grid=element('div',null,detailsPage);grid.className='report-details-grid';
    const summary=element('section',null,grid),settings=element('section',null,grid);
    if(s.orbit){
      element('h2','Orbit & stars',summary);
      element('p',s.orbit.note,summary);
      const derived=element('table',null,summary);
      const headings=element('tr',null,element('thead',null,derived));
      for(const column of ['Quantity','Value','Basis'])element('th',column,headings).scope='col';
      const values=element('tbody',null,derived);
      for(const {name,value,role} of s.orbit.rows){
        const row=element('tr',null,values);
        for(const cell of [name,value,role])element('td',cell,row);
      }
    }
    element('h2','Current model settings',settings);
    element('p',[model.geometry,model.donor&&model.donor+' fills its Roche lobe',s.atmosphere,'Tidal distortion: '+(model.surface_physics.distortion?'on':'off'),'Irradiation: '+(model.surface_physics.irradiation?'on':'off')].filter(Boolean).join(' · '),settings);
    element('p',model.mass_ratio_definition+' · phase zero: '+model.phase_zero_definition,settings);
    const table=element('table',null,settings);
    const head=element('tr',null,element('thead',null,table));
    for(const header of ['Parameter',s.record.fit?'Value ± 1σ':'Value','Unit','Role'])element('th',header,head).scope='col';
    const tbody=element('tbody',null,table);
    for(const row of s.rows){
      const tr=element('tr',null,tbody);
      const value=row.uncertainty_status==='available'?String(row.value)+' '+parameterErrorLabel(row):row.value;
      const role=row.role+(row.uncertainty_status==='unavailable'?' (error unavailable)':'');
      for(const cell of [String(row.parameter).replaceAll('_',' '),value,row.unit,role])element('td',String(cell??'—'),tr);
    }
    element('h2','Computation and fit',detailsPage);
    element('p',[label('model-status-text'),compute.model_phase_count&&compute.model_phase_count+' completed phases','Resolution setting: '+compute.quality].filter(Boolean).join(' · '),detailsPage);
    if(s.exact){
      const fit=s.record.fit;
      const rmsLabel=fit?.joint?'Main-band residual RMS: ':'Residual RMS: ';
      element('p',rmsLabel+label('rms-stat')+' (normalized flux)'+(fit?.joint?'':' · Reduced χ²: '+label('chi-stat')),detailsPage);
      if(fit){
        const chi=fit.joint&&Number.isFinite(fit.reduced_chi2)?' · combined reduced χ²: '+fit.reduced_chi2.toPrecision(4):'';
        element('p',(fit.joint?'Joint fit: ':'Local fit: ')+fit.parameters.join(', ')+' · '+fit.evaluations+' evaluations · '+(fit.converged?'converged':'not converged')+chi+'. '+fit.note,detailsPage);
        if(fit.uncertainty_warning)element('p',fit.uncertainty_warning,detailsPage).className='report-warning';
      }
    } else element('p','No current exact fit statistics are included.',detailsPage);
    plot(detailsPage,'time-curve','Unfolded observations',label('time-origin'));
    return report;
  }
  const style=element('style',reportCSS,document.head);
  style.id='phoebe-print-style';
  function clearPrint(){
    $('phoebe-print-copy')?.remove();
    document.body.classList.remove('phoebe-printing');
  }
  window.addEventListener('afterprint',clearPrint);
  dialog.addEventListener('close',clearPrint);
  button.onclick=()=>{
    const workspace=$('workbench');
    // A narrow-window tab must not remove its graphs or results from the report.
    workspace?.setAttribute('data-capture','');
    try{
      const s=snapshot();
      if(!s){toast('Load observations first.');return;}
      frozen=build(s);
      host.replaceChildren(frozen);
      dialog.showModal();
    }catch(error){toast('Could not capture the workbench: '+error.message);}
    finally{workspace?.removeAttribute('data-capture');}
  };
  $('print-report-save').onclick=()=>{
    if(!frozen)return;
    download('phoebe-lab-report.html','<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>PHOEBE Lab report</title><style>'+reportCSS+'body{max-width:850px;margin:2em auto;padding:0 1em}@media print{body{margin:0;padding:0}}</style><body>'+frozen.outerHTML+'</body></html>','text/html;charset=utf-8');
  };
  $('print-report-run').onclick=async()=>{
    if(!frozen)return;
    clearPrint();
    const target=frozen.cloneNode(true);target.id='phoebe-print-copy';target.hidden=true;
    document.body.append(target);
    try {
      await Promise.all([...target.querySelectorAll('img')].map(img=>img.decode()));
      document.body.classList.add('phoebe-printing');
      window.print();
    } catch {
      clearPrint();
      toast('Print is unavailable here. Download the report and print it from your browser.');
    }
  };
}

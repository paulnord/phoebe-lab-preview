import {phasePlotPadding,phaseTicks,phaseLabel,displayedPhase,tracePhaseCurve} from './phase-display.mjs';

const finite=Number.isFinite;
const sumLabel=(name,kind)=>name&&kind&&name!==kind?name+' · '+kind:name||kind;
const short=n=>String(Number(n.toPrecision(4)));
const unitText=(series)=>series.kind==='rv'?'km/s':'normalized flux';
const arraysMatch=(a,b)=>Array.isArray(a)&&Array.isArray(b)&&a.length>0&&a.length===b.length;

export function fittedSeries(result, bandLabel) {
  if(!result?.fit?.joint)return [];
  const photometry=Array.isArray(result.photometry)?result.photometry.flatMap((d,i)=>{
    const c=d.comparison;
    if(!arraysMatch(c?.phase,c?.flux)||!arraysMatch(c.phase,c.residual)||!arraysMatch(d.phases,d.model))return [];
    return [{id:'lc-'+i,kind:'lc',label:sumLabel(d.label,d.passband&&bandLabel(d.passband))||'Light curve '+(i+1),
      x:c.phase,y:c.flux,sigma:c.sigma,residual:c.residual,curvePhase:d.phases,curve:d.model,rms:c.rms,
      instantaneous:!!d.instantaneous_display,integrated:+d.integration_seconds>0?d.integration_seconds:null}];
  }):[];
  const velocity=Array.isArray(result.radial_velocity)?result.radial_velocity.flatMap((d,i)=>{
    if(!arraysMatch(d.phase,d.velocity)||!arraysMatch(d.phase,d.residual)||!arraysMatch(d.phases,d.model))return [];
    const component=d.component==='secondary'?'Secondary radial velocity':'Primary radial velocity';
    return [{id:'rv-'+i,kind:'rv',label:sumLabel(d.label,component),
      x:d.phase,y:d.velocity,sigma:d.sigma,residual:d.residual,curvePhase:d.phases,curve:d.model,rms:d.rms}];
  }):[];
  return [...photometry,...velocity];
}

const svg=(tag,attrs={})=>{
  const node=document.createElementNS('http://www.w3.org/2000/svg',tag);
  for(const [key,value] of Object.entries(attrs))node.setAttribute(key,value);
  return node;
};
const appendText=(frame,x,y,value,attrs={})=>{
  const node=svg('text',{x,y,fill:'currentColor','font-size':12,...attrs});
  node.textContent=value;frame.append(node);
};
function yRange(values,sigma,residual,curve) {
  let lo=Infinity,hi=-Infinity;
  for(const i in values){
    if(!finite(values[i]))continue;
    const error=finite(sigma?.[i])&&sigma[i]>0?sigma[i]:0;
    lo=Math.min(lo,values[i]-error);hi=Math.max(hi,values[i]+error);
  }
  for(const v of curve??[])if(finite(v)){lo=Math.min(lo,v);hi=Math.max(hi,v);}
  if(!finite(lo)||!finite(hi))return null;
  if(residual){
    const radius=Math.max(Math.abs(lo),Math.abs(hi),1e-8)*1.08;
    return [-radius,radius];
  }
  const pad=Math.max((hi-lo)*.07,1e-8);
  return [lo-pad,hi+pad];
}
export function fitSeriesChart(series,start,residual=false) {
  const values=residual?series.residual:series.y;
  const limits=yRange(values,series.sigma,residual,residual?null:series.curve);
  if(!limits)return null;
  const width=700,height=residual?146:230;
  const left=Math.max(65,phasePlotPadding.left),right=width-phasePlotPadding.right;
  const top=20,bottom=height-36;
  const px=p=>left+(p-start)*(right-left);
  const [low,high]=limits,py=y=>bottom-(y-low)/(high-low)*(bottom-top);
  const unit=unitText(series),plotKind=residual?'Residuals, observed minus native model':'Observations and native fitted model';
  const frame=svg('svg',{viewBox:`0 0 ${width} ${height}`,role:'img','aria-label':series.label+': '+plotKind+' ('+unit+') versus orbital phase'});
  const plot=svg('g'), clip=svg('clipPath',{id:residual?'joint-series-residual-clip':'joint-series-model-clip'});
  clip.append(svg('rect',{x:left,y:top,width:right-left,height:bottom-top}));frame.append(clip);
  plot.setAttribute('clip-path','url(#'+clip.id+')');
  for(const phase of phaseTicks(start)){
    const x=px(phase);
    frame.append(svg('line',{x1:x,y1:top,x2:x,y2:bottom,stroke:'#ddd9e4'}));
    appendText(frame,x,bottom+15,phaseLabel(phase),{'text-anchor':'middle'});
  }
  for(let i=0;i<=4;i++){
    const value=low+(high-low)*i/4,label=Math.abs(value)<1e-13?0:value,y=py(value);
    frame.append(svg('line',{x1:left,y1:y,x2:right,y2:y,stroke:residual&&i===2?'#7b7588':'#ddd9e4'}));
    appendText(frame,left-5,y+4,short(label),{'text-anchor':'end'});
  }
  frame.append(svg('path',{d:`M${left},${top}V${bottom}H${right}`,fill:'none',stroke:'#716c7f'}));
  appendText(frame,left,13,residual?'Observed − model ('+unit+')':unit);
  appendText(frame,(left+right)/2,height-3,'Orbital phase',{'text-anchor':'middle'});
  if(!residual) {
    const path=[];
    const sink={moveTo:(x,y)=>path.push('M'+x.toFixed(3)+' '+y.toFixed(3)),lineTo:(x,y)=>path.push('L'+x.toFixed(3)+' '+y.toFixed(3))};
    tracePhaseCurve(sink,series.curvePhase,series.curve,px,py,start);
    plot.append(svg('path',{d:path.join(' '),fill:'none',stroke:'#087c83','stroke-width':2}));
  }
  const bars=[],points=[];
  for(let i=0;i<values.length;i++){
    if(!finite(series.x[i])||!finite(values[i]))continue;
    const x=px(displayedPhase(series.x[i],start)),y=py(values[i]);
    const error=series.sigma?.[i];
    if(finite(error)&&error>0)bars.push(`M${x.toFixed(2)} ${py(values[i]-error).toFixed(2)}V${py(values[i]+error).toFixed(2)}`);
    points.push(`M${x.toFixed(2)} ${y.toFixed(2)}h0`);
  }
  if(bars.length)plot.append(svg('path',{d:bars.join(' '),fill:'none',stroke:'#7769a9',opacity:.32}));
  plot.append(svg('path',{d:points.join(' '),fill:'none',stroke:'#5543a8','stroke-width':3.5,'stroke-linecap':'round',opacity:.70}));
  frame.append(plot);
  return frame;
}
export function bindFittedSeriesViewer({panel,bandLabel,getPhaseStart}) {
  const select=panel.querySelector('select'),view=panel.querySelector('#joint-series-charts');
  const meta=panel.querySelector('#joint-series-meta'),title=panel.querySelector('#joint-series-title');
  const primary=panel.querySelector('#joint-series-model-plot'),residual=panel.querySelector('#joint-series-residual-plot');
  let previous=null,series=[],drawKey='';
  function draw(){
    const data=series.find(s=>s.id===select.value);
    view.hidden=!data;
    if(!data){drawKey='';return;}
    const start=getPhaseStart(),key=data.id+'/'+start;
    if(drawKey===key)return;
    drawKey=key;title.textContent=data.label;
    const exposure=data.instantaneous?' · Instantaneous curve; residuals use individual exposures.'
      :data.integrated?' · Exposure averaging: '+data.integrated+' s.':'';
    meta.textContent=data.x.length+' observations'+(finite(data.rms)?' · RMS '+short(data.rms)+' '+unitText(data):'')+exposure;
    primary.replaceChildren(...[fitSeriesChart(data,start)].filter(Boolean));
    residual.replaceChildren(...[fitSeriesChart(data,start,true)].filter(Boolean));
  }
  select.addEventListener('change',draw);
  return result=>{
    if(previous!==result){
      previous=result;drawKey='';
      series=fittedSeries(result,bandLabel);
      panel.hidden=!series.length;
      const byKind=(kind,label)=>{
        const items=series.filter(d=>d.kind===kind);
        if(!items.length)return [];
        const group=document.createElement('optgroup');group.label=label;
        group.append(...items.map(d=>new Option(d.label,d.id)));
        return [group];
      };
      select.replaceChildren(new Option('Main workbench plots','workbench'),...byKind('lc','Fitted light curves'),...byKind('rv','Fitted radial velocities'));
      if(!series.length){primary.replaceChildren();residual.replaceChildren();}
    }
    draw();
  };
}

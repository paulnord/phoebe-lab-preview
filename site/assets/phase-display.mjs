// Presentation only: native computations and fitted phase zero are unchanged.
export const phasePlotPadding = Object.freeze({left:49,right:18});
export const phaseStart = shifted => shifted ? -.25 : -.5;
export const phaseTicks = start => Array.from({length:5},(_,i)=>start+i/4);
export const phaseLabel = phase => phase.toFixed(2).replace('-', '−');
export const displayedPhase = (phase,start) => {
  const d=phase-start;
  return start+d-Math.floor(d);
};

// Native curves are sampled on [-.5,.5]. Draw their two periodic copies
// independently, clipped by the caller. Never bridge a partial curve or a seam.
export function tracePhaseCurve(ctx,phases,values,px,py,start) {
  for(const offset of start>-.5?[0,1]:[0]){
    let started=false;
    for(let i=0;i<phases.length;i++){
      const x=phases[i]+offset,y=values[i];
      if(!Number.isFinite(x)||!Number.isFinite(y)){started=false;continue;}
      if(started)ctx.lineTo(px(x),py(y));else ctx.moveTo(px(x),py(y));
      started=true;
    }
  }
}

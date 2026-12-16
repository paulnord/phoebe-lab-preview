// Average a periodic, piecewise-linear light curve over an exposure centered on
// each requested phase. The end of one orbit and start of the next share a seam.
// Called after prediction (including signed correction) and before data scaling.
export function integrateCurve(curve, seconds, period) {
  if (!seconds || !curve) return curve;
  if(!(seconds>0 && Number.isFinite(seconds)))return null;
  const mean=exposureMean(curve,period);
  if(!mean)return null;
  const average=t=>mean(t,seconds);
  return {...curve,model:curve.phases.map(average),averageAt:average};
}

// Compile the antiderivative once, including for observations with unequal exposures.
export function exposureMean(curve,period) {
  const x=curve.phases, y=curve.model, n=x.length-1;
  if (!(period>0 && Number.isFinite(period)) || n<1 || Math.abs(x[n]-x[0]-1)>1e-8)
    return null;
  const area=new Float64Array(n+1), slope=new Float64Array(n);
  for(let i=0;i<n;i++){
    const step=x[i+1]-x[i];
    if(!(step>0))return null;
    slope[i]=(y[i+1]-y[i])/step;
    area[i+1]=area[i]+step*(y[i]+y[i+1])/2;
  }
  function primitive(t){
    const cycles=Math.floor(t-x[0]);
    t-=cycles;
    let i=0, end=n;
    while(end-i>1){
      const mid=(i+end)>>1;
      if(x[mid]<=t)i=mid;
      else end=mid;
    }
    const dt=t-x[i];
    return cycles*area[n]+area[i]+dt*(y[i]+dt*slope[i]/2);
  }
  return (t,seconds)=>{
    const width=seconds/(86400*period);
    return (primitive(t+width/2)-primitive(t-width/2))/width;
  };
}

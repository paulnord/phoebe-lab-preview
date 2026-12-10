// Derived from the current model inputs, not from the displayed RV points.
// Nominal solar mass parameter and radius (IAU 2015 Resolution B3).
const solarGM=1.3271244e20, solarRadius=6.957e8;
const positive=x=>Number.isFinite(x)&&x>0;
const fmt=x=>x.toLocaleString('en-US',{maximumSignificantDigits:4,useGrouping:false});

export function orbitSummary(p,mesh=null,modelUnavailable=false) {
  const {period,inclination,eccentricity:e,omega,mass_ratio:q,primary_mass:m1}=p;
  if(!positive(period)||!positive(q)||!positive(m1)||!(e>=0&&e<1)||!Number.isFinite(inclination))return null;
  const m2=m1*q,total=m1+m2;
  const a=Math.cbrt(solarGM*total*(period*86400/(2*Math.PI))**2)/solarRadius;
  if(!positive(a))return null;
  const rows=[];
  const add=(name,value,unit='',role='Model setting')=>rows.push({name,value:fmt(value)+(unit?' '+unit:''),role});
  const scale='From entered mass scale';
  add('Period',period,'d');
  add('Inclination',inclination,'°');
  add('Eccentricity',e);
  if(e>0&&Number.isFinite(omega))add('Periastron angle',omega,'°');
  add('Mass ratio (M₂/M₁)',q);
  add('Primary mass',m1,'M☉','Entered mass scale');
  add('Secondary mass',m2,'M☉',scale);
  add('Relative semimajor axis',a,'R☉',scale);
  if(e>0){
    add('Closest separation',a*(1-e),'R☉',scale);
    add('Farthest separation',a*(1+e),'R☉',scale);
  }
  if(!modelUnavailable)for(const [component,label] of [['primary','Primary'],['secondary','Secondary']]){
    const constrained=p.contact||(p.semidetached&&p.donor===component);
    const r=constrained?mesh?.radius_over_sma?.[component]:p['radius_'+component];
    if(positive(r)){
      add(label+' R/a',r,'',constrained?'Native PHOEBE geometry':'Volume-equivalent radius fraction');
      add(label+' radius',r*a,'R☉',scale+'; volume-equivalent');
    }else if(constrained)rows.push({name:label+' radius',value:'—',role:'Needs current native geometry'});
  }
  return {rows,note:(modelUnavailable?'No valid model here; orbital values describe the entered settings only. ':'')+
    'Physical sizes and masses use the entered primary mass and mass ratio. This fit uses photometry; displayed RVs do not set the scale.'};
}

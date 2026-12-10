// Confidence labels describe display-surrogate evidence only. They never alter
// native PHOEBE fit bounds, statistics, or exports.
export function prepareCoordinates(values,keys,bounds,margin=.15){
  const x=[];let outside=false,edge=false;
  for(const key of keys){
    const value=values[key],[lo,hi]=bounds[key],span=hi-lo;
    if(!Number.isFinite(value)||value<lo-margin*span||value>hi+margin*span)return null;
    outside ||= value<lo||value>hi;
    const held=Math.max(lo,Math.min(hi,value));
    edge ||= held-lo<.10*span||hi-held<.10*span;
    x.push(2*(held-lo)/span-1);
  }
  return {x,outside,edge};
}

export function classifyCoordinates(prepared,nearest,validatedLimit){
  if(!prepared||!Number.isFinite(nearest)||nearest>1.25*validatedLimit)return null;
  if(prepared.outside||nearest>validatedLimit)return 'outside';
  if(prepared.edge||nearest>.72*validatedLimit)return 'caution';
  return 'good';
}

const rocheFraction=q=>{const u=Math.cbrt(q);return .49*u*u/(.6*u*u+Math.log1p(u));};
// Circular synchronous PHOEBE volume radius. Polynomial fit to libphoebe's
// critical_volume over -2 <= ln(companion/free mass) <= 2 (both Lab donors).
// Max absolute deviation from native on a 1001-point check is 5.3e-10 in R/a.
const criticalCoefficients=[.379863241054871,-.0881935095316269,.0030949971652855,
  .00140994023522535,-.000145973175137992,-.0000270469540548518,.00000545238349943478,
  4.83220462342754e-7,-1.80580506850514e-7,-6.27279083424796e-9,4.32952018239976e-9,1.37514549687395e-11];
export function freeLobeRadius(q,donor){
  const x=Math.log(donor==='secondary'?q:1/q);
  return criticalCoefficients.reduceRight((sum,c)=>sum*x+c,0);
}
const percent=x=>(100*x).toFixed(1)+'%';
const named=component=>component==='primary'?'Primary':'Secondary';
export function geometryPhysicalIssue(p){
  if(!Number.isFinite(p.mass_ratio)||p.mass_ratio<=0)return {
    reason:'No model · mass ratio must be positive',
    title:'A binary needs two positive masses',
    detail:'The mass ratio is the secondary mass divided by the primary mass. It cannot be zero or negative.',
    action:'Set Mass ratio to a positive value.'
  };
  if(p.contact){
    if(Number.isFinite(p.fillout_factor)&&p.fillout_factor>0&&p.fillout_factor<1)return null;
    return {
      reason:'No model · contact fill-out must stay between the inner and outer Roche surfaces',
      title:'The shared envelope is outside the contact model',
      detail:'At 0% fill-out the stars just meet; at 100% the envelope hits the outer Roche surface.'+
        (Number.isFinite(p.fillout_factor)?' Current fill-out: '+percent(p.fillout_factor)+'.':''),
      action:'Set Fill-out factor strictly between 0 and 1.'
    };
  }
  if(p.semidetached){
    const free=p.donor==='primary'?'secondary':'primary';
    const critical=freeLobeRadius(p.mass_ratio,p.donor);
    const fill=p['radius_'+free]/critical;
    if(p['radius_'+free]<=critical-1e-9)return null;
    return {
      reason:'No model · the free '+free+' also fills its Roche lobe',
      title:'The second star is also at its Roche limit',
      detail:'The '+free+' is about '+percent(fill)+' of its Roche-lobe radius (R/a = '+critical.toFixed(4)+'). A semi-detached model allows only the donor to fill its lobe.',
      action:'Reduce '+named(free)+' radius. If the system actually has a shared envelope, try Contact instead.'
    };
  }
  const pLobe=rocheFraction(1/p.mass_ratio);
  const sLobe=rocheFraction(p.mass_ratio);
  const separation=1-p.eccentricity;
  const sum=p.radius_primary+p.radius_secondary;
  if(sum>=separation)return {
    reason:'No model · the detached stellar surfaces overlap at periastron',
    title:'The stars would overlap at closest approach',
    detail:separation>0
      ? 'Their combined radii are '+percent(sum/separation)+' of the distance between their centers at periastron. Detached stars must stay separate.'
      : 'This orbit leaves no positive separation at periastron.',
    action:'Reduce a stellar radius or lower Eccentricity to increase the closest separation.'
  };
  const limit=.995*separation;
  const primaryFull=p.radius_primary>limit*pLobe;
  const secondaryFull=p.radius_secondary>limit*sLobe;
  if(!primaryFull&&!secondaryFull)return null;
  const fills=[];
  if(primaryFull)fills.push('primary '+percent(p.radius_primary/(separation*pLobe)));
  if(secondaryFull)fills.push('secondary '+percent(p.radius_secondary/(separation*sLobe)));
  return {
    reason:'No model · a detached star fills its Roche lobe at periastron',
    title:'The detached model reaches a Roche limit',
    detail:'Estimated lobe fill at closest approach: '+fills.join(', ')+'. A detached model requires both stars to stay inside their lobes.',
    action:primaryFull&&secondaryFull
      ? 'Reduce both radii or lower Eccentricity.'
      : 'Reduce '+(primaryFull?'Primary':'Secondary')+' radius or lower Eccentricity. If that star fills its lobe in a circular system, try Semi-detached.'
  };
}

export function geometryPhysicalReason(p){return geometryPhysicalIssue(p)?.reason??null;}

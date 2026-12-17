// Inference for the frozen, eccentric-detached correction. Calibration uses
// the same 512 unique phases as Direct. Fluxes never depend on observations.
import {eccentricAnomalyAtPhase} from '../eccentric-orbit.mjs';
import {overlap} from '../discs.mjs';
import {conjunction} from '../../assets/mesh-guidance.mjs';
import {verified, tensors} from './load.mjs';
import {grazingModels} from './grazing-models.mjs';

const rad=Math.PI/180;
const clip=(x,a,b)=>Math.max(a,Math.min(b,x));
function smooth(x) {
  const u=clip(x,0,1);
  return u*u*(3-2*u);
}
export async function loadGrazing(band, request) {
  const info=grazingModels[band];
  if(!info) return null;
  const content=await verified(info.file,{sha256:{[info.file]:info.sha256}},request);
  const names=['teff','logg','mu','logI','cont','dip','edge'];
  const arrays=await tensors(content,names);
  if(arrays.some((a,i)=>a.length!==[63,13,41,63*13*41,19,15,1][i] || !a.every(Number.isFinite)))
    throw Error('Invalid grazing tables');
  return {...Object.fromEntries(names.map((k,i)=>[k,arrays[i]])),band};
}

export function correctionRegion(p) {
  if(p.contact || p.semidetached || (p.hot_atmosphere && p.hot_atmosphere!=='standard') ||
     (p.companion_atmosphere && p.companion_atmosphere!=='ck2004') || p.native_physical_inputs)
    return null;
  const {primary_teff:t, temperature_ratio:k, eccentricity:e, primary_mass:m, mass_ratio:q,
         radius_primary:r, radius_secondary:s, period, omega}=p;
  if(!(t>=3800 && t<=19500 && t*k>=3500 && t*k<=21500 && k>=.52 && k<=1.17 &&
       m>=.5 && m<=6 && q>=.14 && q<=1.5 && period>=.45 && period<=22 &&
       e>=.08 && e<=.50 && r+s>=.09 && r+s<=.21 && r/(r+s)>=.22 && r/(r+s)<=.78 &&
       Math.cos(rad*p.inclination)<=.52 && Math.abs(e*Math.sin(rad*omega))>=.105)) return null;
  const a=4.20828*Math.cbrt(m*(1+q)*period**2);
  const g1=4.438+Math.log10(m/(a*r)**2),g2=4.438+Math.log10(m*q/(a*s)**2);
  if(Math.min(g1,g2)<2.65 || Math.max(g1,g2)>4.94) return null;
  const geo=conjunction(p,Math.sin(rad*omega)>0);
  const weight=smooth((geo.impact-.92)/.032)*smooth((1.08-geo.impact)/.035);
  return weight>0 ? {...geo,g1,g2,weight} : null;
}
function bracket(a,x) {
  let i=0;
  while(i<a.length-2 && a[i+1]<x) i++;
  return [i,clip((x-a[i])/(a[i+1]-a[i]),0,1)];
}
function interp(a,y,x) {
  const [i,u]=bracket(a,x);
  return y[i]*(1-u)+y[i+1]*u;
}
// Interpolate log intensity in temperature and gravity, then integrate I(mu)*mu.
function profile(tab,t,g) {
  const [i,u]=bracket(tab.teff,t), [j,v]=bracket(tab.logg,g);
  const n=tab.mu.length,values=new Float64Array(n);
  const row=(i,k)=>{
    const offset=(i*tab.logg.length+j)*n+k;
    return (1-v)*tab.logI[offset]+v*tab.logI[offset+n];
  };
  let power=0,lower=0,upper=0;
  for(let k=0;k<n;k++) {
    const a=row(i,k),b=row(i+1,k),mu=tab.mu[k];
    values[k]=Math.exp((1-u)*a+u*b);
    const weight=mu*(tab.mu[Math.min(k+1,n-1)]-tab.mu[Math.max(0,k-1)]);
    power+=weight*values[k];lower+=weight*Math.exp(a);upper+=weight*Math.exp(b);
  }
  return {values,power,slope:Math.log(upper/lower)/Math.log(tab.teff[i+1]/tab.teff[i]),
          limb:1-values[3]/power};
}
function dot(x,y,offset=0) {
  let sum=0;
  for(let i=0;i<x.length;i++) sum+=x[i]*y[i+offset];
  return sum;
}

export function applyGrazing(curve,p,tab) {
  if(!curve) return null;
  const geo=correctionRegion(p);
  if(!geo) return curve;
  if(!tab || tab.band!==curve.passband || curve.model.length!==513 ||
     curve.multiband!=='direct' || !curve.model.every(y=>Number.isFinite(y)&&y>0)) return null;
  const {g1,g2,center,secondary,weight}=geo;
  const {radius_primary:r, radius_secondary:s, mass_ratio:q, eccentricity:e,
         primary_teff:t,temperature_ratio:k}=p;
  const a=profile(tab,t,g1),b=profile(tab,t*k,g2);
  const total=a.power*r*r+b.power*s*s;
  const f1=a.power*r*r/total, f2=1-f1;
  const back=secondary?s:r, tb=secondary?t*k:t, gb=secondary?g2:g1, star=secondary?b:a;
  const dist=Number(p.distortion),irrad=Number(p.irradiation),rho=r+s;
  const spin=dist*(1+q)*(r**4+s**4/q)/rho;
  const cosI=Math.cos(rad*p.inclination),sinI=Math.sin(rad*p.inclination);
  const cosW=Math.cos(rad*p.omega),sinW=Math.sin(rad*p.omega);
  const anomaly=eccentricAnomalyAtPhase(e,p.omega);
  const continuum=new Float64Array(512), medianSamples=new Float64Array(512);
  const loss=new Float64Array(512), blend=new Float64Array(512);
  const lambert=x=>(Math.sqrt(Math.max(0,1-x*x))+(Math.PI-Math.acos(clip(x,-1,1)))*x)/Math.PI;
  for(let i=0;i<512;i++){
    const x=i/512-.5,E=anomaly(x),u=Math.cos(E)-e,v=Math.sqrt(1-e*e)*Math.sin(E);
    const d=1-e*Math.cos(E),along=u*sinW+v*cosW;
    const sep=Math.hypot(u*cosW-v*sinW,along*cosI),z=along*sinI/d,z2=z*z;
    const a1=dist*f1*q*(r/d)**3,a2=dist*f2/q*(s/d)**3;
    const tide=(amp,atm)=>-1.6*(1+.32*(atm.limb-.47)+.055*(atm.slope-3))*amp*(1.5*z2-.5);
    const t1=tide(a1,a),t2=tide(a2,b);
    const v1=irrad*f1*a.slope/12*k**4*(s/d)**2,v2=irrad*f2*b.slope/12*(r/d)**2/k**4;
    const h1=v1*lambert(z),h2=v2*lambert(-z),heated=h1+h2;
    const terms=[t1+t2,heated,t1-t2,h1-h2,a1+a2,(v1+v2)*(1-z2),v1+v2,
      (a1*r-a2*s)/d*(5*z2-3)*z*6,(t1*r+t2*s)/d*6,
      (a1*r*r+a2*s*s)/d**2*(35*z2*z2-30*z2+3)*4,
      t1*(q+1)*(r/d)**3*70+t2*(1+1/q)*(s/d)**3*70,
      (h1*s+h2*r)/d*5,(h1-h2)*z,heated*dist,
      t1*(a.slope-3)+t2*(b.slope-3),h1*(a.slope-3)+h2*(b.slope-3),
      t1*(a.limb-.47)*5+t2*(b.limb-.47)*5,h1*(a.limb-.47)*5+h2*(b.limb-.47)*5,
      10*(h1*k**4*(s/d)**2+h2*(r/d)**2/k**4)];
    continuum[i]=1+dot(terms,tab.cont);
    medianSamples[i]=continuum[i]-overlap(sep,r,s)*(z>0?a.power:b.power)/total;
    const dx=Math.abs((x-center+1.5)%1-.5);
    if(dx>=tab.edge[0]) continue;
    blend[i]=weight*smooth((tab.edge[0]-dx)/(tab.edge[0]-.0206));
    const pen=1-sep/rho,bulge=dist*(q*r**4+s**4/q)/rho/d**3;
    const depth=Math.max(0,pen-dot([.001,.001*dist,spin,bulge],tab.dip));
    const mu=Math.sqrt(Math.min(.98,.08**2+.73*Math.max(0,pen)*rho/back));
    const contrast=interp(tab.mu,star.values,mu)/total;
    const factor=4/(3*Math.PI)*Math.sqrt(2*r*s)*rho*contrast;
    const amp=[1,dist,Math.log(tb/8000),gb-4,(star.limb-.47)*5,back/rho-.5,irrad,
               mu,mu*mu,Math.sqrt(Math.max(0,pen)),(mu-.18)*(star.limb-.47)*5];
    loss[i]=factor*depth**1.5*Math.exp(clip(dot(amp,tab.dip,4),-1,1));
  }
  medianSamples.sort();
  const med=(medianSamples[255]+medianSamples[256])/2;
  const model=curve.model.slice();
  for(let i=0;i<512;i++) if(blend[i]) model[i]+=blend[i]*(continuum[i]/med-loss[i]-model[i]);
  model[512]=model[0];
  if(!model.every(y=>Number.isFinite(y)&&y>0)) return null;
  return {...curve,model,grazingFit:true,grazingWeight:weight,previewConfidence:curve.outside?'outside':'caution'};
}

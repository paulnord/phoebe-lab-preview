// Geometry-specific native residual models. The same module supplies offline and browser predictions.
import {eccentricOrbit} from '../eccentric-orbit.mjs';
import {overlap} from '../discs.mjs';
const pi=Math.PI;
const limit=(x,a,b)=>Math.min(b,Math.max(a,x));
const lobe=q=>{const a=Math.cbrt(q);return .49*a*a/(.6*a*a+Math.log1p(a))};
const median=a=>a.slice().sort((x,y)=>x-y)[Math.floor(a.length/2)];
function profile(t){
  const u=limit(.64-.15*Math.log(t/6000),.22,.80),n=14;
  const edge=Array.from({length:n},(_,i)=>Math.sqrt((i+1)/n));
  const I=Array.from({length:n},(_,i)=>1-u+u*Math.sqrt(1-(i+.5)/n));
  const avg=I.reduce((a,b)=>a+b,0)/n;
  return edge.map((r,i)=>[r,(I[i]-(I[i+1]??0))/avg]);
}
export function basis(mode,p,n=257){
 const q=p.mass_ratio,e=p.eccentricity,w=p.omega*pi/180,i=p.inclination*pi/180,ci=Math.cos(i),si=Math.sin(i);
 const l1=lobe(1/q),l2=lobe(q),c=mode==='contact',semi=mode.startsWith('semi');
 const r=c?l1*(1+.12*p.fillout_factor):mode==='semi_primary'?l1:p.radius_primary;
 const s=c?l2*(1+.12*p.fillout_factor):mode==='semi_secondary'?l2:p.radius_secondary;
 const t=p.primary_teff,T=t*p.temperature_ratio;
 const J=Math.expm1(26160/t)/Math.expm1(26160/T);
 const w1=r*r/(r*r+s*s*J),w2=1-w1;
 const d=mode==='detached'?+p.distortion:1,h=+p.irradiation,f1=r/l1/(1-e),f2=s/l2/(1-e);
 const b=ci*(1-e*e)/((1+Math.abs(e*Math.sin(w)))*(r+s));
 const ell=1.33*d*(w1*q*r**3+w2/q*s**3)*si**2;
 const heat=h*.16*(w1*s*s-w2*r*r)*si;
 const orbit=e?eccentricOrbit(p.inclination,e,p.omega):null;
 const profile1=profile(t),profile2=profile(T);
 function blocked(sep,back,front,P){
   if(sep>=back+front)return 0;if(sep+back<=front)return 1;
   return P.reduce((a,[z,wt])=>a+wt*overlap(sep/back,z,front/back),0);
 }
 const raw=Array.from({length:n},(_,j)=>{
   const ph=j/(n-1)-.5,theta=2*pi*ph;
   const orb=orbit?orbit(ph):{sep:Math.hypot(Math.sin(theta),ci*Math.cos(theta)),primary:Math.cos(theta)>=0};
   const lost=orb.primary?w1*blocked(orb.sep,r,s,profile1):w2*blocked(orb.sep,s,r,profile2);
   return Math.max(.001,1-lost-ell*Math.cos(2*theta)-heat*Math.cos(theta));
 });
 const mid=median(raw);
 const axis=4.2083*Math.cbrt(p.primary_mass*(1+q)*p.period*p.period);
 const g1=4.438+Math.log10(p.primary_mass/(axis*r)**2),g2=4.438+Math.log10(p.primary_mass*q/(axis*s)**2);
 const feat=[.86*Math.min(b,1.9),.8*ci,1.9*(r+s),.48*Math.log(r/s),
              .37*Math.log(J),.46*Math.log(q),.72*f1,.72*f2,.30*Math.log(t/6300),.19*(g1-4),
              .16*(g2-4),1.7*e*Math.cos(w),1.4*e*Math.sin(w),.50*d,.42*h,3.3*ell,3.8*heat,
              c?.55*p.fillout_factor:0];
 return {x:feat,base:raw.map(v=>v/mid)};
}
export function predict(spec,mode,p){
 const m=spec.modes[mode];if(!m)return null;
 const {base,x}=basis(mode,p);
 let near=Infinity;const coeff=m.bias.slice(),k=coeff.length;
 for(let j=0;j<m.centers.length;j++){
   const a=m.centers[j];let v=0;for(let z=0;z<x.length;z++)v+=(a[z]-x[z])**2;
   near=Math.min(near,v);
   const ker=Math.exp(-m.gamma*v);
   for(let z=0;z<k;z++)coeff[z]+=ker*m.weights[j][z];
 }
 const native=Array.from({length:129},(_,j)=>coeff.reduce((a,v,k)=>a+v*m.components[k][j],m.mean[j]));
 const out=base.map((b,j)=>b+(j%2?(native[(j-1)/2]+native[(j+1)/2])/2:native[j/2]));
 if(!out.every(v=>Number.isFinite(v)&&v>0))return null;
 const norm=median(out);
 return {flux:out.map(v=>v/norm),distance:Math.sqrt(near)};
}

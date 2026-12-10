// Add geometric detail only between the learned phase nodes; the released
// surrogate and its admission checks are unchanged. This is a display guide.
import {eccentricOrbit} from './eccentric-orbit.mjs';

const TAU=2*Math.PI;
const wrap=x=>x-Math.floor(x+.5);

// Convert true longitude to PHOEBE phase, unwrapping the bracket around
// each conjunction before the search. Half an orbit is not generally 0.5.
function meanAt(lon,w,e) {
 const nu=lon-w;
 const E=2*Math.atan2(Math.sqrt(1-e)*Math.sin(nu/2),Math.sqrt(1+e)*Math.cos(nu/2));
 return E-e*Math.sin(E);
}
function bisect(a,b,inside,first) {
 for(let i=0;i<32;i++){
  const mid=(a+b)/2;
  if(inside(mid)===first)b=mid;
  else a=mid;
 }
 return (a+b)/2;
}

export function narrowWindows(p,step) {
 // Detached stars only. Close to a Roche lobe, spherical contacts are not
 // a reliable proxy for the tidal surface.
 if(p.contact||p.semidetached||p.irradiation||p.inclination<70)return [];
 const radius=p.radius_primary+p.radius_secondary;
 if(radius>.23)return [];
 const lobe=q=>{const u=Math.cbrt(q);return .49*u*u/(.6*u*u+Math.log1p(u));};
 if(p.distortion&&(p.radius_primary>.55*(1-p.eccentricity)*lobe(1/p.mass_ratio)||
                   p.radius_secondary>.55*(1-p.eccentricity)*lobe(p.mass_ratio)))return [];
 const e=p.eccentricity,w=p.omega*Math.PI/180, origin=meanAt(Math.PI/2,w,e);
 const orbit=eccentricOrbit(p.inclination,e,p.omega);
 const windows=[];
 for(const lon of [Math.PI/2,3*Math.PI/2]){
  const center=wrap((meanAt(lon,w,e)-origin)/TAU);
  const start=center+wrap((meanAt(lon-Math.PI/4,w,e)-origin)/TAU-center);
  const end=center+wrap((meanAt(lon+Math.PI/4,w,e)-origin)/TAU-center);
  const inside=t=>orbit(t).sep<radius;
  if(inside(start)||inside(end))continue;
  let a=start,b=end;
  for(let i=0;i<36;i++){
   const u=(2*a+b)/3,v=(a+2*b)/3;
   if(orbit(u).sep<orbit(v).sep)b=v;
   else a=u;
  }
  const peak=(a+b)/2;
  if(!inside(peak))continue;
  const lo=bisect(start,peak,inside,true),hi=bisect(peak,end,inside,false);
  if(hi-lo<=6*step)windows.push({lo,peak,hi});
 }
 return windows;
}

export function refineBetweenNodes(phases,model,p,rawFlux) {
 const n=phases.length-1,step=1/n;
 const windows=narrowWindows(p,step);
 if(!windows.length)return null;
 const base=phases.map(rawFlux);
 const norm=base.slice().sort((a,b)=>a-b)[base.length>>1];
 const extra=new Set();
 for(const {lo,peak,hi} of windows){
  // Include mid-eclipse even if the dip fits entirely inside a single cell.
  for(const [a,b] of [[lo,peak],[peak,hi]]){
   for(let j=0;j<=12;j++)extra.add(wrap(a+(b-a)*j/12));
  }
  // Continue through adjacent coarse cells: the interpolation correction
  // also removes the artificial ramp outside first/last contact.
  for(let j=Math.floor((lo+.5)*n);j<Math.ceil((hi+.5)*n);j++)
   for(let k=1;k<4;k++)extra.add(wrap((j+k/4)*step-.5));
 }
 const pairs=phases.map((x,i)=>[x,model[i]]);
 for(const x of extra){
  const u=(x+.5)*n;
  if(Math.abs(u-Math.round(u))<1e-9)continue;
  const i=Math.floor(u),t=u-i;
  const y=model[i]*(1-t)+model[i+1]*t+(rawFlux(x)-base[i]*(1-t)-base[i+1]*t)/norm;
  if(!Number.isFinite(y)||y<=0)return null;
  pairs.push([x,y]);
 }
 pairs.sort((a,b)=>a[0]-b[0]);
 return {phases:pairs.map(x=>x[0]),model:pairs.map(x=>x[1]),narrowEclipseGuide:true};
}

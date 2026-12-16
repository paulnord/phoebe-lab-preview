// Display-only, local reradiation of a point-source bolometric flux.
// Coordinates and stellar radii use the same units (orbital semimajor axis).
const norm=v=>Math.hypot(...v);
const sub=(a,b)=>a.map((v,i)=>v-b[i]);
const dot=(a,b)=>a.reduce((sum,v,i)=>sum+v*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
export function facetCenter(vertices){
  return [0,1,2].map(i=>vertices.reduce((sum,v)=>sum+v[i],0)/3);
}
export function facetNormal(vertices,origin){
  const n=cross(sub(vertices[1],vertices[0]),sub(vertices[2],vertices[0]));
  const length=norm(n), facing=dot(n,sub(facetCenter(vertices),origin))<0?-1:1;
  return length?n.map(v=>facing*v/length):[0,0,0];
}
export function irradiatedTemperature(base,other,radius,normal,offset,efficiency){
  const d=norm(offset);
  if(!(radius>0 && d>0 && efficiency>0))return base;
  const cos=Math.max(0,Math.min(1,dot(normal,offset)/d));
  return (base**4+efficiency*other**4*Math.min(1,radius/d)**2*cos)**.25;
}
const palettes={
  thermal:[[36,21,79],[96,48,128],[155,59,118],[201,80,85],[233,117,52],[245,182,66]],
  rainbow:[[58,25,130],[29,87,217],[0,176,219],[52,189,83],[249,221,43],[224,49,40]],
};
const clamp01=t=>Math.max(0,Math.min(1,t));
const exponent=g=>Number.isFinite(g)&&g>0?g:1;
export function heatFraction(value,min,max,scale='linear',gamma=1){
  if(!(max>min))return 0;
  const raw=scale==='log'&&min>0?
    Math.log(Math.max(min,value)/min)/Math.log(max/min):(value-min)/(max-min);
  return clamp01(raw)**exponent(gamma);
}
export function heatValueAtColor(f,min,max,scale='linear',gamma=1){
  if(!(max>min))return min;
  const raw=clamp01(f)**(1/exponent(gamma));
  return scale==='log'&&min>0?min*(max/min)**raw:min+(max-min)*raw;
}
export function temperatureColor(value,min,max,mode='thermal',scale='linear',gamma=1){
  const palette=mode==='rainbow'?palettes.rainbow:palettes.thermal;
  const t=heatFraction(value,min,max,scale,gamma)*(palette.length-1);
  const lo=Math.floor(t),hi=Math.ceil(t),f=t-lo;
  return 'rgb('+palette[lo].map((v,i)=>Math.round(v*(1-f)+palette[hi][i]*f)).join(',')+')';
}
export function sphereDirections(rings,azimuths){
  const dirs=[[1,0,0],[-1,0,0]];
  for(let ring=1;ring<rings;ring++)for(let j=0;j<azimuths;j++){
    const a=Math.PI*ring/rings,b=2*Math.PI*j/azimuths;
    dirs.push([Math.cos(a),Math.sin(a)*Math.cos(b),Math.sin(a)*Math.sin(b)]);
  }
  return dirs;
}
export function ringFaces(rings,n){
  const faces=[], index=(r,j)=>2+(r-1)*n+j%n;
  for(let j=0;j<n;j++){
    faces.push([0,index(1,j),index(1,j+1)],[1,index(rings-1,j+1),index(rings-1,j)]);
    for(let r=1;r<rings-1;r++)faces.push([index(r,j),index(r+1,j),index(r+1,j+1)],[index(r,j),index(r+1,j+1),index(r,j+1)]);
  }
  return faces;
}

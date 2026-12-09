// Desktop/Colab share these calculations; exact PHOEBE remains authoritative.
const equal=(a,b)=>typeof b==='number' ? Number.isFinite(a)&&Math.abs(a-b)<=Math.max(1e-12,Math.abs(b)*1e-10) : a===b;
export function hotPreview(specs, dataset, p, hashes) {
  if (!dataset || dataset.model_disabled || !hashes) return null;
  const model=specs.find(m=>m.accepted===true && (m.atlas_id??m.id)===dataset.atlas_id &&
    m.mode===p.hot_atmosphere && m.passband===dataset.native_passband &&
    ['Bolometric:900-40000','Johnson:V'].every(b=>/^[a-f0-9]{64}$/.test(m.table_sha256?.[b])&&hashes?.[b]===m.table_sha256[b]) &&
    Object.entries(m.fixed??{}).every(([key,value])=>equal(p[key],value)));
  if (!model) return null;
  const {keys,lo,hi,powers,coefficients,phases}=model;
  const vars=keys.map(k=>k==='secondary_teff'?p.primary_teff*p.temperature_ratio:p[k]);
  if (vars.some((v,i)=>!Number.isFinite(v)||v<lo[i]||v>hi[i])) return null;
  const scaled=vars.map((v,i)=>2*(v-lo[i])/(hi[i]-lo[i])-1);
  const term=powers.map(row=>row.reduce((v,n,i)=>v*scaled[i]**n,1));
  const y=Array(phases.length).fill(0);
  for(let i=0;i<term.length;i++)for(let j=0;j<y.length;j++)y[j]+=term[i]*coefficients[i][j];
  if(model.response==='log_relative_flux')for(let j=0;j<y.length;j++)y[j]=Math.exp(y[j]);
  if(y.some(v=>!Number.isFinite(v)||v<=0))return null;
  return {phases,model:y,previewConfidence:'caution',hotLocal:true};
}

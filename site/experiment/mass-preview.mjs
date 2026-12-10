// The exploratory light curve varies geometry, but not atmosphere gravity
// outside the supported mass domain. Never apply a held mass to native work.
export function heldPrimaryMass(p) {
  const m=p.primary_mass;
  if(!Number.isFinite(m)||p.irradiation||(!p.contact&&!p.semidetached&&p.distortion))return null;
  if(p.semidetached){
    if(m>=.8 && m<1.2)return 1.2;
    if(m>3.5 && m<=4.2)return 3.5;
    return null;
  }
  return p.primary_teff===6300 && m>=.8 && m<=3.0 && m!==1.2 ? 1.2 : null;
}

export function holdMassPreview(curve,mass) {
  if(!curve || curve.boundaryHeld || curve.previewConfidence==='outside' || curve.omitted?.length)return null;
  return {...curve,primaryMassHeld:mass,previewConfidence:'outside',exploratory:true};
}

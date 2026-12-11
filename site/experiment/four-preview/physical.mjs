// Fixed columns and applicability masks come directly from the native Lab configuration for each mode and mesh.
export function createPhysicalEncoder(spec, wasm) {
  const index=new Map(spec.feature_names.map((name,i)=>[name,i]));
  const shapeBuffer=wasm.malloc(3*8);
  let lastShape=null;

  function geometry(p) {
    const q=p.mass_ratio, e=p.eccentricity;
    const key=p.contact ? `C/${q}/${p.fillout_factor}` : `L/${q}/${e}`;
    if (lastShape?.key===key) return lastShape;
    if (p.contact) {
      if (!wasm.contact_shape(q,p.fillout_factor,shapeBuffer)) throw Error('PHOEBE could not resolve the common envelope.');
      const [primary,secondary,potential]=new Float64Array(wasm.memory.buffer,shapeBuffer,3);
      lastShape={key,primary,secondary,potential};
    } else {
      const primary=wasm.critical_radius(q,e), secondary=wasm.critical_radius(1/q,e);
      if (!(primary>0 && secondary>0)) throw Error('PHOEBE could not resolve the Roche lobes.');
      lastShape={key,primary,secondary};
    }
    return lastShape;
  }

  return function encode(p,quality,passband) {
    if (passband!=='Johnson:V') throw Error('These previews require Johnson V.');
    if (!['preview','refined'].includes(quality)) throw Error('Unknown mesh quality.');
    for (const k of ['contact','semidetached','distortion','irradiation']) {
      if (typeof p[k]!=='boolean') throw Error(`Missing or invalid ${k} setting.`);
    }
    const atmosphere=p.hot_atmosphere??'standard';
    const hot=atmosphere!=='standard';
    if (!['standard','blackbody','tmap_sdO'].includes(atmosphere) || !['primary','secondary'].includes(p.donor) ||
        (p.contact && p.semidetached) || ((p.contact || p.semidetached) && (hot || p.eccentricity!==0)))
      throw Error('Unsupported geometry or atmosphere.');
    const limits=hot ? spec.hot_limits : p.semidetached ? spec.semi_limits : spec.limits;
    for (const [name,[min,max]] of Object.entries(limits)) {
      if (!Number.isFinite(p[name]) || p[name]<min || p[name]>max) throw Error(`Check ${name} (${min} to ${max}).`);
    }
    if (hot && !(Number.isFinite(p.hot_efficiency) && p.hot_efficiency>=0 && p.hot_efficiency<=1))
      throw Error('Missing or invalid heating efficiency.');
    if ((hot && p.hot_loghefrac!==undefined || atmosphere==='tmap_sdO') &&
        !(Number.isFinite(p.hot_loghefrac) && p.hot_loghefrac>=-1.55 && p.hot_loghefrac<=-.42)) throw Error('Check the TMAP helium abundance.');
    const mode=hot ? atmosphere : p.contact ? 'contact' : p.semidetached ? 'semi-'+p.donor : 'detached';
    const x=Float64Array.from(spec.templates[mode][quality]);
    function set(name,value) {
      const i=index.get(name);
      if (i===undefined || !Number.isFinite(value)) throw Error('Invalid preview feature '+name);
      x[i]=value;
    }
    const shape=geometry(p);
    const axis=spec.axis_unit_Rsun*Math.cbrt(p.primary_mass*(1+p.mass_ratio)*p.period**2);
    set('inputs.period_d__ln',Math.log(p.period));
    set('inputs.inclination_deg__cos',Math.cos(p.inclination*Math.PI/180));
    set('inputs.eccentricity',p.eccentricity);
    set('inputs.omega_deg__e_cos',p.eccentricity*Math.cos(p.omega*Math.PI/180));
    set('inputs.omega_deg__e_sin',p.eccentricity*Math.sin(p.omega*Math.PI/180));
    set('inputs.mass_primary_Msun__ln',Math.log(p.primary_mass));
    set('inputs.q_M2_over_M1__ln',Math.log(p.mass_ratio));
    set('inputs.temperature_ratio_T2_T1',p.temperature_ratio);
    set('derived.mass_secondary_Msun',p.primary_mass*p.mass_ratio);
    set('derived.semi_major_axis_Rsun',axis);
    set('inputs.irradiation_enabled',Number(p.irradiation));
    set('inputs.irradiation_method__horvat',Number(p.irradiation));
    set('inputs.irradiation_method__none',Number(!p.irradiation));
    if (p.contact) {
      set('inputs.radius_constraint.fillout_factor',p.fillout_factor);
      set('derived.common_envelope_potential',shape.potential);
    }
    const roche=p.contact || p.semidetached || p.distortion;
    for (const star of ['primary','secondary']) {
      const constrained=p.contact || (p.semidetached && p.donor===star);
      const radius=constrained ? shape[star] : p['radius_'+star];
      if (!constrained) {
        const limit=shape[star]-(p.semidetached ? spec.free_lobe_tolerance : 0);
        if (radius>limit) throw Error(`The ${star} must stay inside its Roche lobe.`);
        set('inputs.radius_constraint.'+star+'_requiv_over_a',radius);
      }
      set('derived.'+star+'_requiv_over_a',radius);
      set('derived.'+star+'_requiv_Rsun',radius*axis);
      set('inputs.'+star+'.surface__roche',Number(roche));
      set('inputs.'+star+'.surface__sphere',Number(!roche));
      set('inputs.'+star+'.teff_K__ln',Math.log(p.primary_teff*(star==='primary' ? 1 : p.temperature_ratio)));
    }
    if (hot) set('inputs.secondary.irradiation_reflection_fraction_bol',p.hot_efficiency);
    if (atmosphere==='tmap_sdO') set('inputs.primary.log10_He_H_by_number',p.hot_loghefrac);
    return x;
  };
}

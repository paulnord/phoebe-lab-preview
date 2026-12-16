function szHer(passband, count){
  const label=passband.replace(':',' ');
  return Object.freeze({
    path:'examples/observed-sz-her-'+passband.replace(':','-').toLowerCase()+'.csv',
    name:'SZ Herculis · '+label,
    passband,
    description:'Published differential '+label+' photometry · secondary donor · q=0.4715 guidance · no point uncertainties',
    time_system:'HJD',
    period:.8180837,
    epoch:2454588.167997,
    parameters:Object.freeze({contact:false,semidetached:true,donor:'secondary',inclination:87.566,
      radius_primary:.318,temperature_ratio:4881/7262,mass_ratio:.4715,eccentricity:0,omega:90,
      period:.8180837,epoch:2454588.167997,distortion:false,irradiation:false}),
    provenance:Object.freeze({catalog:'CDS J/AJ/143/34 table2',doi:'10.1088/0004-6256/143/2/34',
      url:'https://cdsarc.cds.unistra.fr/viz-bin/cat/J/AJ/143/34',
      selection:'All '+count+' published '+label+' rows with original HJD and differential magnitude. No published point uncertainty.',
      instrument:'https://www.oato.inaf.it/blazars/webt/korea-astronomy-space-science-institute-sobaek-telescope-mt-sobaek-korea/',
      notes:'Lee et al. (2012), Table 2. The Sobaek filter set guides the Johnson B/V and Cousins R/I assignments. Each band retains its own observation times. The model starts from the same geometry in every band.'}),
  });
}

const ORIGINAL_OBSERVATION_EXAMPLES=Object.freeze({
  'observed-sz-her-b':szHer('Johnson:B',435),
  'observed-sz-her':szHer('Johnson:V',437),
  'observed-sz-her-r':szHer('Cousins:R',439),
  'observed-sz-her-i':szHer('Cousins:I',417),
  'observed-v1128-tau':Object.freeze({
    path:'examples/observed-v1128-tau-johnson-v.csv',
    passband:'Johnson:V',
    name:'V1128 Tauri · Johnson V',
    description:'Published differential Johnson V photometry · model phase zero aligned to the alternate conjunction · q=0.534 guidance · no point uncertainties',
    time_system:'HJD',
    period:.305371,
    published_primary_epoch:2454842.3470,
    epoch:2454842.4996855,
    parameters:Object.freeze({contact:true,semidetached:false,donor:'primary',inclination:86,
      fillout_factor:.134,temperature_ratio:6400/6200,mass_ratio:.534,eccentricity:0,omega:90,
      period:.305371,epoch:2454842.4996855,distortion:false,irradiation:false}),
    provenance:Object.freeze({catalog:'CDS J/AJ/148/126 table3',doi:'10.1088/0004-6256/148/6/126',
      url:'https://cdsarc.cds.unistra.fr/viz-bin/cat/J/AJ/148/126',
      selection:'All 690 published V1128 Tau Johnson V rows; original HJD and differential magnitude; no published point uncertainty.',
      published_primary_epoch_hjd:2454842.3470,
      spectroscopic_epoch_hjd:2453864.7026,
      spectroscopic_period_days:.3053707,
      spectroscopic_source:'https://doi.org/10.1088/0004-6256/136/2/586',
      component_label_crosscheck:'https://www.raa-journal.org/issues/all/2011/v11n5/202203/P020220325510030141420.pdf',
      phoebe_epoch_convention:'https://ui.phoebe-project.org/docs/latest/tutorials/t0s',
      model_alignment:'PHOEBE t0_supconj initialized one half-period later at HJD 2454842.4996855; this does not revise the published eclipse timing.'}),
  }),
});

const v1128Extra=(passband,file,count)=>{
  const base=ORIGINAL_OBSERVATION_EXAMPLES['observed-v1128-tau'];
  const label=passband.replace(':',' ');
  return Object.freeze({...base,passband,path:'examples/'+file,
    name:'V1128 Tauri · '+label,description:base.description.replace('Johnson V',label),
    provenance:Object.freeze({...base.provenance,selection:base.provenance.selection.replace('690',String(count)).replace('Johnson V',label)})
  });
};
export const OBSERVATION_EXAMPLES=Object.freeze({...ORIGINAL_OBSERVATION_EXAMPLES,
  'observed-v1128-tau-b':v1128Extra('Johnson:B','observed-v1128-tau-johnson-b.csv',555),
  'observed-v1128-tau-r':v1128Extra('Cousins:R','observed-v1128-tau-cousins-r.csv',617),
});

export function observationDataset(preset,parsed){
  if(!preset || !parsed?.rows?.length)throw Error('The published observation table is empty.');
  const values=parsed.rows.map(row=>row.cells.slice(0,2).map(Number));
  if(values.some(row=>row.length!==2 || row.some(value=>!Number.isFinite(value))))
    throw Error('The published observation table contains a non-numeric time or magnitude.');
  return {name:preset.name,synthetic:false,x_kind:'time',y_kind:'magnitude',
    x:values.map(row=>row[0]),y:values.map(row=>row[1]),period:preset.period,epoch:preset.epoch,
    time_system:preset.time_system,description:preset.description,comments:parsed.comments,provenance:{...preset.provenance}};
}

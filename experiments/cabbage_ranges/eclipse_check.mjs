// Prepare preview curves and native challenge phase grids.
import fs from 'node:fs';
import {gunzipSync} from 'node:zlib';
import {makeCabbageRangePredictor,phases} from '../../site/experiment/cabbage-range-predict.mjs';
import {narrowWindows} from '../../site/experiment/narrow-eclipse.mjs';
const spec=JSON.parse(gunzipSync(fs.readFileSync(new URL('../../site/experiment/cabbage-range-model.json.gz',import.meta.url))));
const predict=makeCabbageRangePredictor(spec);
const params={contact:false,semidetached:false,donor:'secondary',epoch:0,
 inclination:88.727929,radius_primary:.016,radius_secondary:.016,temperature_ratio:1,
 mass_ratio:1,eccentricity:.2,omega:88.277895,period:70,primary_teff:6300,primary_mass:1.2,
 fillout_factor:.2,irradiation:false};
const cases={
 'Between nodes':{},
 'Circular, phase seam':{eccentricity:0,period:22,inclination:89.5,radius_primary:.025,radius_secondary:.031,temperature_ratio:.89,mass_ratio:.84},
 'Eccentric deep secondary':{eccentricity:.29,omega:83,period:23,inclination:88.95,radius_primary:.045,radius_secondary:.041,temperature_ratio:.89},
 'Near grazing':{eccentricity:.2,omega:88.28,inclination:88.53,period:39,radius_primary:.0165,radius_secondary:.0165},
 'Cool compact known example':{inclination:85.20357,radius_primary:.0970656,radius_secondary:.0651305,
 temperature_ratio:.8106246,mass_ratio:.7187863,eccentricity:.0876321,omega:270.10797,
 period:3.01551968733,primary_mass:1.0692714,primary_teff:5095},
};
const out=[];
for(const [label,mods] of Object.entries(cases))for(const distortion of [false,true]){
 const p={...params,...mods,distortion}, guide=predict(p);
 if(!guide?.narrowEclipseGuide)throw Error(label+' not covered');
 const base=phases.map(x=>guide.model[guide.phases.indexOf(x)]);
 const windows=narrowWindows(p,1/128);
 out.push({label,p,guide,phases,base,windows});
}
console.log(JSON.stringify(out));

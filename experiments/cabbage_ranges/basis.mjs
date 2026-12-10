import fs from 'node:fs';
import {baseCurve,features,atmosphereSupport,physicalInput} from '../../site/experiment/cabbage-range-predict.mjs';
const rows=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(rows.map(({mode,p:raw,blackbody=false})=>{const p=blackbody||mode==='semi_primary'?physicalInput(mode,raw):raw;return {
 x:features(mode,p,'scale'), z:features(mode,p,'photo'), base:baseCurve(mode,p), atmosphere:blackbody||atmosphereSupport(mode,p)
};})));

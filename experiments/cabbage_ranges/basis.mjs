import fs from 'node:fs';
import {baseCurve,features,atmosphereSupport} from '../../site/experiment/cabbage-range-predict.mjs';
const rows=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(rows.map(({mode,p})=>({
 x:features(mode,p,'scale'), z:features(mode,p,'photo'), base:baseCurve(mode,p), atmosphere:atmosphereSupport(mode,p)
}))));

import fs from 'node:fs';
import {makeCabbageRangePredictor} from '../../site/experiment/cabbage-range-predict.mjs';
const spec=JSON.parse(fs.readFileSync(process.argv[2],'utf8'));
const p=makeCabbageRangePredictor(spec);
const rows=JSON.parse(fs.readFileSync(0,'utf8'));
console.log(JSON.stringify(rows.map(x=>p(x.p)?.model??null)));

import fs from 'node:fs';
import {makeReferenceBase,transform} from '../../site/experiment/observed-range-predict.mjs';
const spec=JSON.parse(fs.readFileSync(0,'utf8'));
const table=JSON.parse(fs.readFileSync(new URL('../../site/study/table.json',import.meta.url)));
const base=makeReferenceBase(table);
const maps=spec.rows.map(p=>({flat:base(spec.mode,p,'flat'),physical:base(spec.mode,p,'physical'),
 discs:spec.mode==='detached'?base(spec.mode,p,'discs'):null,
 raw:transform(spec.mode,p,spec.bounds,'raw'),geometry:transform(spec.mode,p,spec.bounds,'geometry')}));
console.log(JSON.stringify(maps));

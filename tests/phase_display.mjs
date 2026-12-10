import assert from 'node:assert/strict';
import {displayedPhase,phaseStart,phaseTicks,tracePhaseCurve} from '../site/assets/phase-display.mjs';

assert.deepEqual(phaseTicks(phaseStart(false)),[-.5,-.25,0,.25,.5]);
assert.deepEqual(phaseTicks(phaseStart(true)),[-.25,0,.25,.5,.75]);
assert.equal(displayedPhase(-.5,-.25),.5);
assert.equal(displayedPhase(-.375,-.25),.625);
assert.equal(displayedPhase(.75,-.25),-.25);
assert.equal(displayedPhase(0,-.25),0);
const path=[], ctx={moveTo:(x,y)=>path.push(['M',x,y]),lineTo:(x,y)=>path.push(['L',x,y])};
tracePhaseCurve(ctx,[-.5,-.25,0,.25,.5],[1,2,3,NaN,1],x=>x,y=>y,-.25);
assert.deepEqual(path,[['M',-.5,1],['L',-.25,2],['L',0,3],['M',.5,1],['M',.5,1],['L',.75,2],['L',1,3],['M',1.5,1]]);
console.log('Phase coordinates and partial curve gaps passed.');

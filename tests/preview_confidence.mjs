import assert from 'node:assert/strict';
import {prepareCoordinates,classifyCoordinates,geometryPhysicalReason,geometryPhysicalIssue,freeLobeRadius} from '../site/experiment/preview-confidence.mjs';

const bounds={a:[0,10],b:[-1,1]},keys=['a','b'];
let prepared=prepareCoordinates({a:5,b:0},keys,bounds);
assert.equal(classifyCoordinates(prepared,.2,1),'good');
prepared=prepareCoordinates({a:.2,b:0},keys,bounds);
assert.equal(classifyCoordinates(prepared,.2,1),'caution');
prepared=prepareCoordinates({a:10.5,b:0},keys,bounds);
assert.equal(prepared.outside,true);assert.equal(classifyCoordinates(prepared,.4,1),'outside');
assert.equal(prepareCoordinates({a:12,b:0},keys,bounds),null);
assert.equal(classifyCoordinates(prepareCoordinates({a:5,b:0},keys,bounds),1.3,1),null);

const base={mass_ratio:.75,radius_primary:.21,radius_secondary:.17,eccentricity:0,
  contact:false,semidetached:false,donor:'primary',fillout_factor:.25};
assert.equal(geometryPhysicalReason(base),null);
assert.match(geometryPhysicalReason({...base,radius_primary:.7}),/Roche lobe|overlap/);
assert.equal(geometryPhysicalReason({...base,semidetached:true,radius_secondary:.12}),null);
assert.match(geometryPhysicalReason({...base,semidetached:true,radius_secondary:.5}),/free secondary/);
assert.equal(geometryPhysicalReason({...base,contact:true}),null);
assert.match(geometryPhysicalReason({...base,contact:true,fillout_factor:1}),/contact fill-out/);
assert.equal(geometryPhysicalIssue(base),null);
assert.match(geometryPhysicalIssue({...base,mass_ratio:0}).action,/positive/);
assert.match(geometryPhysicalIssue({...base,contact:true,fillout_factor:1}).detail,/Current fill-out: 100.0%/);
const semi=geometryPhysicalIssue({...base,semidetached:true,radius_secondary:.5});
assert.match(semi.detail,/secondary is about 140\.9%.*R\/a = 0\.3548/);
assert.match(semi.action,/Reduce Secondary radius.+try Contact/);
const sz={...base,semidetached:true,donor:'secondary',mass_ratio:.49};
assert.ok(Math.abs(freeLobeRadius(sz.mass_ratio,sz.donor)-.44380706496461597)<1e-9);
assert.equal(geometryPhysicalReason({...sz,radius_primary:.44380}),null);
assert.match(geometryPhysicalIssue({...sz,radius_primary:.44382}).detail,/R\/a = 0\.4438/);
assert.equal(geometryPhysicalReason({...sz,mass_ratio:.25,radius_primary:.50}),null);
const overlap=geometryPhysicalIssue({...base,eccentricity:.5,radius_primary:.32,radius_secondary:.25});
assert.match(overlap.detail,/114\.0%/);
assert.match(overlap.action,/lower Eccentricity/);
const detached=geometryPhysicalIssue({...base,eccentricity:.3,radius_primary:.32});
assert.match(detached.detail,/Estimated lobe fill.*primary 113\.1%/);
assert.match(detached.action,/try Semi-detached/);
console.log('Preview confidence: green, amber, red, unavailable, and all geometry physical gates passed');

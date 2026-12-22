'use strict';
const {unavailableEtfs}=require('./support.cjs');
const assert=require('node:assert/strict');
const {riskAverage,questionnaire,allocate}=require('../../dist/logic');
const {build}=require('./plans.cjs');
const {base,low,high,profile,date,audit}=require('./support.cjs');
let n=0;
for(const source of [base,low,high])for(const until of [1,2,3,5,6,10,11,15,16,30])for(const duration of [0,1,2,3,5,6,10,11,15,16,30]){
 const orig=profile('LT','LT',{...source,until,duration});
 const {vg,sc}=questionnaire(orig),r=riskAverage(vg,sc);
 for(const patch of [{},{capital:9900000},{housing:1},{housing:3,houseCountry:'LT',price:30000,cost:1,rate:4,term:20,down:20},{country:'US',citizens:['US'],currency:'USD'},{destination:'DE'},{tolerance:0,maxLoss:0,loss:0,net:1001},{citizens:['BY']},{unavailable:unavailableEtfs},{country:'KZ'}]){
  const v={...orig,...patch},q=allocate(v),p=build(v,date);
  for(const k of ['stocks','bonds','cash','vanguard','schwab','vScore','sScore'])assert.deepEqual(r[k],q[k]);
  audit(v,p);if(p.ready)assert.deepEqual(p.r,allocate(orig));
  n++;
 }
}
console.log('Unmodified risk results by circumstances',n);

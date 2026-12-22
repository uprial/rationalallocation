'use strict';
const {unavailableEtfs}=require('./support.cjs');
const assert=require('node:assert/strict');
const {profile,audit,date,write}=require('./support.cjs');
const {build,accessFor,markets}=require('./plans.cjs');
let count=0;
for(const v of [profile('LT','BY'),profile('US','US'),profile('DE'),profile('PL','RU'),profile('CY','BY'),profile('LT','LT',{unavailable:unavailableEtfs}),profile('US','US',{unavailable:unavailableEtfs}),profile('AE','AM')]){
 const p=build(v,date);
 audit(v,p,true);
 for(const a of p.m.accounts){
  for(const z of a.rows){
   const key=a.key+'-'+z.id,w={...v,unavailable:[...(v.unavailable||[]),key]},q=build(w,date);
   audit(w,q);
   if(q.ready){
    assert.deepEqual(p.r,q.r);assert(!q.m.pieces.some(y=>y.broker===a.key&&y.id===z.id));
   }

   count++;
  }
 }
 if(!v.unavailable)assert.deepEqual(build({...v,unavailable:[]},date),p);
 const bad={...v,exclusions:Object.keys(markets)};audit(bad,build(bad),false);
}
for(const code of ['US','LT']){
 const v=profile(code),pool=accessFor(v).candidates;
 const unavailable=pool.flatMap(k=>['VWCE','VWCE_AS','VWRA','VWRP','FWRA','SPYI','IS3N','VUAA','EXUS','VT','VTI','VXUS','BND','EUNH','IBCA','IBGS','IBGS_AS','EUNA','AGGH','VAGF'].map(f=>k+'-'+f));
 const patch={...v,unavailable},p=build(patch);
 audit(patch,p,true);
 assert(p.m.pieces.filter(z=>z.broker).every(z=>z.fund.type==='mutual'));
}
console.log('R16 exclusions and restore',count);

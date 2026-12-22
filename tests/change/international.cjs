'use strict';
const {unavailableEtfs}=require('./support.cjs');
const assert=require('node:assert/strict');
const {profile,date,units,write}=require('./support.cjs');
const {accessFor,build,register,offer,gate}=require('./plans.cjs');
const regions=require('../fixtures/international.json');
const scenarios=[];
function plan(c,id,overrides={}){
 const v=profile(c,id,overrides),p=build(v,date);
 assert(p.ready,c+'/'+id+' '+p.stop);
 assert.equal(p.m.accounts.flatMap(a=>a.rows).reduce((s,z)=>s+z.weight,0),100-p.r.cash);
 return p.m;
}
// R71. NZ was a stop even for a resident with access to an individual US brokerage account.
for(const c of ['NZ','AU']){
 const key='STK';
 for(const id of ['RU','BY',c,'RU+BY','BY+RU','UA','IN']){
  const v=profile(c,id),a=accessFor(v);
  assert(a.candidates.includes(key),c+'/'+id+' Stake Wall St');
  for(const [until,tickers] of [[20,['BND','VT']],[4,['SGOV','VT']]]){
   const m=plan(c,id,{until,exclusions:['EXP']});
   assert.deepEqual(m.accounts.map(a=>a.key),[key]);
   const account=m.accounts[0];
   assert.equal(account.protection.name,'DriveWealth, LLC');
   assert.equal(account.protection.code,'SEC 8-69161');
   assert.equal(account.protection.scheme,'SIPC');
   assert.deepEqual(account.rows.map(z=>z.id).sort(),tickers);
  }
  for(const t of ['VT','VTI','BND','SGOV','EWU','EWG','VXUS']){
   const q=offer(v,a,key,t);
   assert.equal(q.url,'https://hellostake.com/'+c.toLowerCase()+'/invest/wall-st/stocks/'+t.toLowerCase());
   assert.equal(q.terms,'https://hellostake.com/'+c.toLowerCase()+'/legal/terms-conditions');
   assert.equal(q.fund.ticker,t);
   assert.equal(q.fund.ccy,'USD');
   assert.equal(offer({...v,unavailable:[key+'-'+t]},a,key,t),null);
  }
  assert(!offer(v,a,key,'VWCE'));
  assert(gate({...v,exclusions:[key,'EXP']},1));
  assert(gate({...v,unavailable:unavailableEtfs},1));
  const alternative=plan(c,id,{exclusions:['EXP'],unavailable:['STK-VT']});
  assert.deepEqual(alternative.accounts[0].rows.map(z=>z.id).sort(),['BND','VTI','VXUS']);
  scenarios.push([c,id,key]);
 }
}
assert.deepEqual(plan('AU','BY').accounts.map(a=>a.key),['EXP','STK']);
assert.deepEqual(plan('AU','RU',{capital:15000}).accounts.map(a=>a.key),['EXP']);
for(const c of ['CA','GB','KZ','SG','HK','PH','VE']){
 assert.equal(register.entity('STK',c),null);
 assert.equal(register.entity('EXP',c),null);
}
const moved=build(profile('NZ','RU',{moving:true,future:'AU',moveDate:'2028-07'}),date);
assert(moved.ready);
for(const [m,c] of [[moved.m,'nz'],[moved.future,'au']]){
 const a=m.accounts.find(a=>a.key==='STK');
 assert(a&&a.rows.every(z=>z.url.includes('/'+c+'/')));
}
// R72. ISO codes do not always match the broker's region parameter (AU/AS, IL/IS, PA/PM).
assert.deepEqual(Object.keys(register.intl).sort(),Object.keys({...regions.EO,...regions.HC}).sort());
for(const [branch,group] of Object.entries(regions))for(const [c,[code]] of Object.entries(group)){
 const url=new URL(register.d[register.intl[c]]);
 assert.equal(url.origin,'https://international.schwab.com');
 assert.equal(url.pathname,'/open-account-intro/open-account');
 assert.equal(url.searchParams.get('country'),code);
 assert.equal(url.searchParams.get('branchCode'),branch);
 assert(units[c]);
 for(const id of [c,'RU','BY','DE']){
  const a=plan(c,id,{exclusions:['STK']}).accounts;
  assert.deepEqual(a.map(x=>x.key),['EXP']);
  assert.equal(a[0].protection.code,'SEC 8-16514');
  assert.deepEqual(a[0].rows.map(x=>x.id).sort(),['BND','VT']);
  assert(a[0].rows.every(z=>z.terms.includes('etf-trading')));
  assert.equal(plan(c,id,{until:4}).blocks.find(b=>b.kind==='bonds').id,'SGOV');
  assert(gate(profile(c,id,{unavailable:unavailableEtfs}),1));
  assert(gate(profile(c,id,{restricted:true}),1));
  scenarios.push([c,id,'EXP']);
 }
}
write('international',scenarios);
console.log('R71–72. US brokerage accounts, country-specific products and alternatives',scenarios.length);

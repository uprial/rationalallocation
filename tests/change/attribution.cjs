'use strict';
// Reconstruct each difference in whole percentage points from the binding constraint.
// A label alone is insufficient. Every weight change must have a reason and reconcile.
const assert=require('node:assert/strict'),fs=require('node:fs');
const {build,markets}=require('./plans.cjs');

const {profile,supported,audit:verify}=require('./support.cjs'),base=profile('LT','RU');
const counts={},seen=new Set();let cases=0;
function audit(v){
 const key=JSON.stringify(v);
 assert(!seen.has(key),'Repeated allocation profile');
 seen.add(key);
 const plan=build(v);verify(v,plan,supported(v));
 if(plan.ready){
  const {m,r}=plan;
  for(const [i,names] of [['local','world'],['bonds'],['cash']].entries()){
   const actual=m.pieces.filter(z=>names.includes(z.kind)).reduce((a,b)=>a+b.weight,0);
   assert.equal(2*actual,r.vanguard[i]+r.schwab[i]);
  }
 }
 const reason=plan.stop||'plan';counts[reason]=(counts[reason]||0)+1;cases++;
}
for(const [country,currency] of [['LT','EUR'],['DE','EUR'],['PL','PLN'],['CY','EUR'],['US','USD'],['GB','GBP'],['CA','CAD'],['AU','AUD'],['NZ','NZD'],['RU','RUB']]){
 for(const [until,duration] of [[2,0],[4,4],[5,26],[10,20],[14,15],[23,40]])for(let tolerance=0;tolerance<5;tolerance++)
 for(let reaction=0;reaction<4;reaction++)for(let bond=0;bond<3;bond++)for(const housing of [0,1]){
  audit({...base,country,currency,destination:country,until,duration,holding:tolerance,band:tolerance,reaction,bond,housing});
 }
}
assert.equal(cases,7200);
for(const patch of [{restricted:true},{citizens:['BY'],destination:'RU'},{destination:'RU',until:4,duration:0},{destination:'DE',housing:1},
 {country:'BY',citizens:['CH'],destination:'MULTI',tolerance:5,reaction:3,until:25},{country:'DE',until:0,income:3,capital:500000,duration:60,net:0,currency:'USD'},
 {unavailable:Object.keys(markets).flatMap(k=>[k+'-VWCE',k+'-EUNA'])}])audit({...base,...patch});
console.log('2. Allocation reconciliation',cases,counts);
if(process.env.QA_OUT)fs.writeFileSync(process.env.QA_OUT+'/attribution.json',JSON.stringify({cases,counts},null,1));

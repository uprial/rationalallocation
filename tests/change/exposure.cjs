'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
const {build}=require('./plans.cjs');
const {overlaps}=require('../../dist/accounts.js');
const save=(name,body)=>{if(process.env.QA_OUT)fs.writeFileSync(process.env.QA_OUT+'/'+name+'.json',JSON.stringify(body,null,2))};
const ref=(country,other={})=>require('./support.cjs').legacyProfile(country,country,{currency:country==='US'?'USD':'EUR',...other});
assert(overlaps(['T212','IB']));assert(!overlaps(['SWED','IB']));
const scenarios=[];
for(const [country,patch] of [['DE',{}],['LT',{}],['PT',{}],['US',{}],['DE',{capital:300000}],['LT',{capital:300000}],['DE',{capital:30000}]]){
 const v=ref(country,patch),{b,m}=build(v);
 const keys=m.accounts.map(x=>x.key);
 assert.equal(m.shared,keys.includes('T212')&&keys.includes('IB'));
 assert.equal(m.custody.risks.length,Number(m.shared));
 const stress=[];
 // Income and contributions cease. No appreciation or redemptions from frozen accounts.
 // Bank-only access stays available unless the same provider is explicitly in the shock.
 function check(event,blocked,bankLocked=false){
  const frozen=m.pieces.filter(z=>blocked.includes(z.broker)).reduce((a,p)=>a+p.value,0);
  const liquid=m.amount-frozen+(bankLocked?0:b.reserve);
  const months=Math.floor(liquid/v.expense);
  const short=[12,24,36].map(n=>Math.max(0,n*v.expense-liquid));
  const brute=[12,24,36].map(n=>{let left=liquid,deficit=0;for(let i=0;i<n;++i){deficit+=Math.max(0,v.expense-left);left=Math.max(0,left-v.expense)}return deficit});
  assert.deepEqual(short,brute);assert.equal(liquid+frozen+(bankLocked?b.reserve:0),b.total);
  stress.push({event,blocked,bankLocked,months,short,liquid,frozen});
 }
 for(const key of keys)check('one',[key]);
 if(m.shared)check('shared',['T212','IB']);
 if(country==='LT')check('bank+broker',['SWED'],true);
 if(keys.length>1)check('two',keys.slice(0,2));
 check('all',keys);
 scenarios.push({country,capital:v.capital,keys,shared:m.shared,groups:keys.length-Number(m.shared),stress});
}
assert.equal(scenarios[2].shared,true);
assert.deepEqual(scenarios[2].stress.find(s=>s.event==='shared').short,[6700,18700,30700]);
assert.equal(scenarios[1].stress.find(s=>s.event==='bank+broker').months,92);
save('freezes',scenarios);
// Б25. Same-date issuer snapshots referenced by originals.json. Top holdings are a lower bound.
const sheets={
 VT:{asof:'2026-09-30',usa:62.4,tech:34.2,equities:{Nvidia:4.6,Apple:4.1,Microsoft:3.3,Alphabet:3.1,Amazon:2.1,TSMC:1.6,Broadcom:1.4,Meta:1.4,Micron:1,Tesla:.9}},
 VTI:{asof:'2026-09-30',usa:100,tech:43.1,equities:{Nvidia:7.1,Apple:6.6,Microsoft:5.2,Alphabet:4.9,Amazon:3.3,Broadcom:2.3,Meta:2.2,Micron:1.6,Tesla:1.4}},
 VWCE:{asof:'2026-11-30',usa:62.9,tech:31.9,equities:{Nvidia:3.5,Apple:5.1,Microsoft:3.6}},
 EXS1:{asof:'2026-11-30',equities:{SAP:11.11,Siemens:10.67,'Siemens Energy':6.01}}
};
const exposures=[];
for(const c of ['US','DE']){
 const {m}=build(ref(c));
 const chosen={},byCurrency={},byISIN={};
 for(const p of m.pieces){
  if(p.kind==='cash'){assert.equal(p.weight,2.5);continue}assert(p.broker);
  chosen[p.id]=(chosen[p.id]||0)+p.weight;
  byISIN[p.fund.isin]=(byISIN[p.fund.isin]||0)+p.weight;
  byCurrency[p.fund.ccy]=(byCurrency[p.fund.ccy]||0)+p.weight;
 }
 // Retain the independent pre-change look-through for checking the replacement.
 const w=c==='US'?{VT:59.5,VTI:20.5,BND:17.5}:chosen;
 if(c==='US'){
  assert.deepEqual(chosen,{VTI:57.5,VXUS:22.5,BND:17.5});
  assert(!('VT' in chosen));
  assert.equal(chosen.VXUS+chosen.VTI,w.VT+w.VTI);
 }
 const stocks=Object.keys(w).filter(k=>sheets[k]);
 const [x,y]=stocks.map(k=>sheets[k]);
 assert.equal(x.asof,y.asof);
 const both=Object.keys(x.equities).filter(k=>y.equities[k]>0);
 const overlap=both.reduce((n,k)=>n+Math.min(x.equities[k],y.equities[k]),0);
 const usa=stocks.reduce((n,k)=>n+w[k]*(sheets[k].usa||0)/100,0);
 const tech=stocks.reduce((n,k)=>n+w[k]*(sheets[k].tech||0)/100,0);
 const companies={};
 for(const k of stocks)for(const [stock,weight] of Object.entries(sheets[k].equities))companies[stock]=(companies[stock]||0)+weight*w[k]/100;
 const item={c,date:x.asof,w:chosen,byCurrency,byISIN,reference:{weights:w,usa,tech,companies,both,overlap}};
 assert.equal(Object.keys(byISIN).length,c==='DE'?4:3);assert.equal(byCurrency[c==='US'?'USD':'EUR'],97.5);
 if(c==='US'){
  assert.deepEqual(w,{VT:59.5,VTI:20.5,BND:17.5});assert.equal(both.length,9);assert.equal(usa.toFixed(2),'57.63');assert(Math.abs(tech-29.1845)<1e-8);
  assert(Math.abs(companies.Nvidia-4.1925)<1e-8);assert(Math.abs(usa-chosen.VTI)<.25);
 }else{
  assert.deepEqual(w,{VWCE:59.5,EXS1:20.5,EUNA:8.5,X03G:9});assert.equal(usa.toFixed(2),'37.43');
  assert(Math.abs(companies.SAP-2.27755)<1e-8);
 }
 exposures.push(item);
}
save('lookthrough',exposures);
console.log('Б20, Б21, Б25',scenarios.length,'portfolios',scenarios.reduce((s,z)=>s+z.stress.length*3,0),'freeze horizons, overlap floor',exposures[0].reference.overlap);

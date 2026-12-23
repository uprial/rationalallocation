'use strict';
const assert=require('node:assert/strict');
const {housing,defaultsFor,mortgageRateFor,euStates}=require('../../dist/logic');
const {profile,units}=require('./support.cjs');
// R73. Compare national values, never a currency-area aggregate. Rates are percentages.
const october={AT:3.71,BE:3.87,BG:2.43,CY:3.38,CZ:5.15,DE:4.26,DK:4.14,EE:4.51,ES:3,
 FI:3.39,FR:3.23,GR:3.21,HR:2.93,HU:6.81,IE:3.43,IT:3.70,LT:4.37,LU:3.68,LV:4.60,
 MT:1.85,NL:3.99,PL:6.01,PT:3.12,RO:5.65,SE:2.86,SI:3.28,SK:3.87};
assert.deepEqual(Object.keys(october).sort(),[...euStates].sort());
// R122. Statistics Norway, new household repayment loans secured on dwellings.
// R125. BCB's total, not the separate market and regulated rate series.
// R128. Banco de México nominal SF43426, not the APRC on the same table.
// R129. Ecuador's reference rate, not the maximum or subsidised rate.
// R130. Peru domestic currency. Effective rates use the monthly equivalent.
for(const [c,observed] of [['PE',7.47376207158789],['EC',8.34]]){
 const q=mortgageRateFor(c,units[c]);
 if(q.period==='2026-11')assert.equal(q.effective,observed,c);
 assert(Math.abs((1+q.value/1200)**12-1-q.effective/100)<0.00006,c);
}
const historical={...october,MX:11.29,PE:7.23,EC:8.04,BR:10.69,NO:5.39,AU:6.38,CA:4.43,GB:4.70,NZ:5.17,US:7.15};
const cases={};
for(const [provider,group] of Object.entries(require('../../data/housing/rates.json'))){
 for(const [code,[unit,observed]] of Object.entries(group.markets)){
  const rate=group.effective?Math.round(((1+observed/100)**(1/12)-1)*120000)/100:observed;
  const q=mortgageRateFor(code,unit);
  assert.deepEqual([q.period,q.provider,q.value],[group.period,provider,rate]);
  if(group.period===({PE:'2026-11',EC:'2026-11',US:'2026-12-17'}[code]||'2026-10'))assert.equal(rate,historical[code]);
  cases[code]=rate;
 }
}
assert.deepEqual(Object.keys(cases).sort(),Object.keys(historical).sort());
for(const [c,rate] of Object.entries(cases)){
 const v=profile(c,c,{houseCountry:c,capital:100000,price:100000,down:20,net:9500,expense:1200,housing:3,term:25,cost:2});
 assert.equal(mortgageRateFor(c,units[c])?.value,rate,c);
 assert.equal(mortgageRateFor(c,'XXX'),null);
 const h=housing(v);
 assert.equal(h.rate,rate);
 const k=rate/1200;
 assert.equal(h.payment,Math.ceil(80000*k/(1-(1+k)**-300)));
 assert.equal(housing({...v,rate:0}).rate,0);
 assert.equal(housing({...v,rate:'4,125'}).rate,4.125);
 assert.equal(housing({...v,housing:2}).loan,0);
 assert.equal(housing({...v,currency:'XXX'}).rate,5);
 assert.equal(h.liquid+h.allocated,100000-3600);
}
assert.equal(mortgageRateFor('ZZ','EUR'),null);
// R74. Distinguish the usual deposit from the conditional minimum for a first purchase.
for(const [c,deposit] of Object.entries({AT:10,BE:10,BG:15,CY:20,CZ:20,DK:5,EE:15,FI:5,GR:20,HR:10,
 HU:20,IE:10,IS:20,LT:15,LU:10,LV:10,MT:10,NO:10,PL:20,PT:10,RO:15,SE:10,SI:20,SK:20})){
 assert.equal(defaultsFor(c)[0],deposit,c);
}
const home=(c,patch={})=>housing(profile(c,c,{houseCountry:c,capital:200000,price:100000,down:10,
 net:9500,expense:1200,housing:3,term:25,cost:1,rate:2,...patch}));
for(const c of ['EE','LT']){
 assert.equal(home(c).stress,6);
 assert.equal(home(c,{rate:5}).stress,7);
 assert.equal(home(c,{term:40}).term,30);
}
assert.equal(home('LT').down,10000);
assert.equal(home('LT',{down:5}).down,10000);
assert.equal(home('LT',{down:15}).down,15000);
assert.equal(home('LT',{down:20}).down,20000);
assert.equal(home('NO').stress,7);
assert.equal(home('NO',{rate:undefined}).stress,Math.max(7,Math.round((cases.NO+3)*100)/100));
assert.equal(home('NO',{rate:5}).stress,8);
assert.equal(home('CA').stress,5.25);
assert.equal(home('DE',{term:36}).term,36);
for(const c of ['BG','EE','FI','HR','LT'])assert.equal(home(c,{term:40}).term,30);
console.log('R73–74. National mortgage rates, own funds, terms and stress',Object.keys(cases).length);
// R78. The budget section must not give one universal uplift when the engine uses national floors.
const wording=require('node:fs').readFileSync(require('node:path').join(__dirname,'../../dist/app.js'),'utf8');
for(const phrase of ['в Норвегии на 3 п. п.', 'в Эстонии и Литве 6%', '3 points in Norway', '6% in Estonia and Lithuania']){
 assert(wording.includes(phrase),'R78 '+phrase);
}

'use strict';
// Reference arithmetic is intentionally different from the production implementation.
const assert=require('node:assert/strict'),fs=require('node:fs');
const {housing}=require('../../dist/logic.js'),{build,project}=require('../../dist/portfolio.js');
const now=new Date(2026,11,21),totals={depleted:0,fees:0,zero:0,plans:0,months:0};
const base={...require('./support.cjs').base,country:'DE',living:'',citizens:['DE'],destination:'DE',currency:'EUR',income:0,net:10000,expense:2000,capital:300000,housing:3,houseCountry:'DE',price:100000,down:20,cost:1.1,rate:4,term:20,until:20,duration:25,draw:1800,tolerance:4,reaction:2,experience:2,bond:2};
const ceilRate=(price,milli)=>Number((BigInt(price)*BigInt(milli)+99999n)/100000n);
for(const price of [1,10000,41625,50000,99999,100000,120000,300000,375000,1000000000,99999999999])
for(const cost of [0,1,100,999,1000,1100,1101,2500,3200,6250,8300,8888,10000,55555,60000])
for(const down of [1000,5000,10000,16400,20555,30000,30400,55555,79000,98999,99000])
for(const term of [1,25,40]){
 const v={...base,price,term,cost:(cost/1000).toFixed(3).replace('.',','),down:down/1000};
 const h=housing(v);
 assert.equal(h.fees,ceilRate(price,cost));assert(h.down>=ceilRate(price,down));
 assert.equal(h.need,h.fees+h.down);assert.equal(h.allocated+h.gap,h.need);
 assert.equal(housing({...v,price:h.max}).gap,0);assert(housing({...v,price:h.max+1}).gap>0);
 totals.fees++;
}
for(let term=1;term<=40;term++)for(const desired of [1,100,111,250,450,777,1200,1543]){
 const price=desired*term*12*5/4;
 const h=housing({...base,rate:0,term,price});
 assert.equal(h.loan,desired*term*12);assert.equal(h.payment,desired);totals.zero++;
}
// Independently reconstruct month-end cash flows on each side of the change in residence.
for(const future of ['US','NL','AU','LT'])for(const citizens of [['DE'],['BY'],['RU','LT']])
for(const [until,duration] of [[4,0],[7,2],[0,40],[25,30]])for(const month of [1,12,24,25,41,72,120,240])
for(const buy of [0,3]){
 const moveDate=new Date(Date.UTC(2026,11+month,1)).toISOString().slice(0,7);
 const v={...base,citizens,until,duration,net:4300,moving:true,moveDate,future,housing:buy};
 const plan=build(v,now);
 if(until===0&&month===240){
  let x=300000-6000;
  // Even the maximum central-case stock return cannot sustain withdrawals and the mortgage.
  for(let i=0;i<240;i++)x=Math.max(0,x*1.04**(1/12)-1800);
  assert(!x);assert.equal(plan.stop,'move-amount');totals.depleted++;continue;
 }
 assert(plan.ready);
 const s=project(v,plan),row=s.paths[1],end=(until+duration)*12;
 assert.equal(!!plan.future,month<end);
 const rates=z=>z.pieces.reduce((r,p)=>r+(!p.broker||z.access.defer?0:p.kind==='bonds'?1:4)*p.weight,0)/10000;
 const start=rates(plan.m),later=plan.future?rates(plan.future):start;
 let amount=plan.h.liquid;
 for(let i=1;i<=end;i++){
  const rate=i<=month?start:later;
  const payment=i<=plan.h.term*12?plan.h.payment:0;
  amount=Math.max(0,amount*Math.pow(1+rate,1/12)+(i<=until*12?2300:-1800)-payment);
  if(i===month&&plan.future){
   assert(Math.abs(amount-row.atMove)<1e-5);
   assert.equal(Math.round(amount),plan.future.amount);
   assert.equal(plan.future.pieces.reduce((s,p)=>s+p.value,0),plan.future.amount);
   assert.equal(plan.future.add,month<until*12?2300-(month<plan.h.term*12?plan.h.payment:0):0);
  }
  if(i%12===0)assert(Math.abs(amount-row.points[i/12])<1e-5);
  totals.months++;
 }
 totals.plans++;
}
console.log('Независимый пересчёт',totals);
if(process.env.QA_OUT)fs.writeFileSync(process.env.QA_OUT+'/precision.json',JSON.stringify(totals,null,2));

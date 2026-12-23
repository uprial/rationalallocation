'use strict';
const assert=require('node:assert/strict');
const {profile,audit,date}=require('./support.cjs');
const {build,project,accessFor,offer,rankBrokers}=require('./plans.cjs');
const base=profile('DE','DE',{duration:30}),plain=build(base,date);
assert.equal(build({...base,debt:45000},date).m.amount,plain.m.amount);
// R84. Home equity belongs in net worth, never in the current or future fund orders.
for(const outstanding of [0,80000,220000,350000]){
 const v={...base,housing:1,homeValue:220000,outstanding};
 const p=build(v,date);audit(v,p,true);
 assert.equal(p.h.equity,220000-outstanding);
 assert.equal(p.h.netAssets,v.capital+p.h.equity);
 assert.equal(p.m.amount,plain.m.amount);
 assert.equal(p.m.add,plain.m.add);
 assert.equal(p.m.local,outstanding===220000?20.5:0);
 assert.equal(p.h.payment,0);
 if(p.h.equity<0)assert.equal(p.h.equityShare,null);
}
const mort={...base,housing:3,houseCountry:'DE',price:100000,down:20,rate:4,term:10,cost:2,existing:400};
const loan=build(mort,date);
assert.equal(loan.h.cap,650);
assert.equal(loan.h.monthly,2000-loan.h.payment);
// R85. In today's money, increasing the contribution by the suggested amount must cover
// the purchase. One unit less each month must fall short even after relocation.
for(const v of [base,mort,{...base,moving:true,future:'US',moveDate:'2030-01'}, {...base,until:2}]){
 const one={...v,goal:1,duration:0,purchase:1456789,draw:99999};
 // The signed loan and housing budget do not change with a later top-up.
 const initial=build(one,date);
 const end=n=>project(one,{...initial,b:{...initial.b,surplus:initial.b.surplus+n}}).paths[1].points.at(-1);
 const sim=project(one,initial);
 assert.equal(sim.purchase,one.purchase);
 assert.equal(sim.draw,0);
 assert.equal(sim.paths[1].points.length,one.until+1);
 assert.equal(sim.gap,Math.ceil(one.purchase-end(0)));
 assert(sim.extra>0&&end(sim.extra)>=one.purchase&&end(sim.extra-1)<one.purchase);
 const cheaper={...one,purchase:1000},ok=project(cheaper,build(cheaper,date));
 assert.equal(ok.gap,0);assert.equal(ok.extra,0);
 for(const duration of [30,45,60]){
  const regular={...v,goal:0,duration,purchase:one.purchase};
  const r=project(regular,build(regular,date));
  assert.equal(r.purchase,0);assert.equal(r.draw,v.draw);assert.equal(r.paths[1].points.length,duration+v.until+1);
 }
}
// R86. IR first, then avoid the known IB/T212 overlap before comparing purchase coverage.
const lt=profile('LT','LT',{duration:30}),x=accessFor(lt);
assert.deepEqual(x.venuePool,['SWED','IB','T212','LY']);
assert.deepEqual(rankBrokers(x,[],{SWED:0,IB:60,T212:95,LY:60}).slice(0,2),['SWED','IB']);
assert.deepEqual(rankBrokers(x,['IB'],{T212:95,LY:60}),['LY','T212']);
assert.deepEqual(rankBrokers(x,[],{T212:95,LY:60}),['T212','LY']);
assert.deepEqual(build(lt,date).m.accounts.map(a=>a.key),['IB','LY']);
for(const broker of x.venuePool){
 const v={...lt,exclusions:x.venuePool.filter(k=>k!==broker)},p=build(v,date);
 audit(v,p,true);assert.deepEqual(p.m.accounts.map(a=>a.key),[broker]);
 assert(p.m.accounts[0].rows.every(z=>(z.fund.type==='mutual')===(broker==='SWED')));
}
for(const id of ['LT','BY','RU','BY+RU']){
 const v=profile('LT',id),xx=accessFor(v);
 assert.equal(xx.candidates.includes('IB'),!id.includes('BY'));
 assert(offer(v,xx,'LY','VWCE').url.includes('/lt/etf/'));
 assert(offer(v,xx,'LY','VAGF'));
}
assert(!accessFor({...lt,us:true}).candidates.length);
assert(!accessFor({...lt,citizens:['BY'],permit:'none'}).candidates.length);
console.log('R84–86. Existing mortgages, purchase gaps, savings, custody order and four LT options');

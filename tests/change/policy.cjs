'use strict';
const assert=require('node:assert/strict');
const {profile,high,date,household}=require('./support.cjs');
const {build,project,strategy,expensesBook}=require('../../dist/portfolio');
const {allocate,planHousing}=require('../../dist/logic');
const v=profile('DE','DE',{...high,capital:300000,net:4250,expense:2000,draw:2000,until:20,duration:60});
const plan=build(v,date),sim=project(v,plan);
for(let y=0;y<=v.until;y++){
 const r=allocate({...v,until:v.until-y}),[w,l,b,c]=sim.weightsAt(y*12);
 assert.deepEqual([w+l,b,c],[r.stocks,r.bonds,r.cash],'year '+y);
}
assert(sim.weightsAt(240)[0]+sim.weightsAt(240)[1]<plan.r.stocks);
for(const [years,n] of [[4.99,1],[5,2],[10,2],[14.99,2],[15,3],[19.99,3],[20,4],[24.99,4],[25,4]]){
 assert.equal(strategy(v,plan.r,years*12000,1000).target,n);
}
assert.equal(strategy({...v,destination:'CA'},plan.r,300000,1000).target,6);
assert(plan.m.regions.every(x=>x.count===plan.m.accounts.filter(a=>a.region===x.region).length));
const h=planHousing(household({housing:2,capital:606000,price:300000,cost:5}));
assert.equal(h.price,120000);
assert.equal(h.equityShare,20);
assert.equal(h.requested,300000);
assert.equal(planHousing({...v,housing:1,homeValue:220000,outstanding:20000}).over,500000);
const mort=planHousing(household({housing:3}));
assert(mort.equityShare<=20&&mort.price<mort.requested&&mort.loan>0);
assert.equal(mort.price,mort.down+mort.loan);
for(const c of ['DE','FR','IT','ES']){
 const m=build(profile(c,c,{capital:920000,duration:30}),date).m;
 assert(m.local>0&&Math.abs(m.local-20*920000/917000)<=.25,c);
 const bonds=m.blocks.filter(b=>b.kind==='bonds');
 assert.equal(bonds.length,2,c);
 assert.equal(bonds.filter(b=>b.anchor===c).length,1,c);
 assert(Math.abs(bonds[0].weight-bonds[1].weight)<=.5);
}
// «Как это работает». Контроль условий, при которых меняется состав портфеля.
for(const [until,local] of [[5,false],[6,true]]){
 const x=profile('DE','DE',{goal:1,purchase:40000,duration:0,until});
 assert.equal(build(x,date).m.local>0,local);
}
for(const [capital,housing,invested,target] of [[60000,0,57000,1],[63000,0,60000,2],[63000,2,50000,1]]){
 const x=profile('DE','DE',{duration:30,capital,housing,houseCountry:'DE',price:10000,cost:0});
 const {m,b}=build(x,date);
 assert.deepEqual([b.reserve,m.amount,m.target],[3000,invested,target]);
}
// Unchanged answers must preserve risk weights across brokers. Local funds may
// depend on the catalogue. Do not require the automatic plan to omit them.
for(const country of ['AE','BH','CH','CO','EC','GG','GH','HN','IM','JE','KW','MD','MK','MX','OM','PE','QA','RS','SV','TH','TZ','UG','ZM']){
 const x=profile(country,'FR',{destination:'FR',currency:'EUR',capital:53000,net:2500,expense:1000,
  goal:0,duration:30,until:20,knowledge:0,appetite:0});
 const auto=build(x,date);
 assert(auto.ready,country);
 const solo=build({...x,exclusions:auto.m.access.venuePool.filter(k=>k!=='T212')},date);
 assert(solo.ready,country);
 for(const p of [auto,solo])assert.deepEqual([p.r.stocks,p.r.bonds,p.r.cash,p.m.amount],[60,35,5,50000],country);
 assert.deepEqual([solo.m.world,solo.m.local],[39,21],country);
 assert.deepEqual(solo.m.blocks.filter(b=>b.kind==='bonds').map(b=>[b.anchor||'world',b.weight]),
  [['world',17.5],['FR',17.5]],country);
}
const lt=profile('LT','BY',{duration:30}),normal=build(lt,date);
assert(!normal.m.pieces.some(b=>b.id==='SWB'));
const only=build({...lt,exclusions:normal.today.venuePool.filter(k=>k!=='SWED')},date);
assert(only.m.pieces.some(b=>b.id==='SWB'&&b.kind==='bonds'&&b.fund.active));
assert(expensesBook.funds.SWB.pct>.5);
const base=sim.paths[1];
assert(base.costs.fund>0&&base.costs.fund>base.first.fund&&base.costs.trade>0);
assert(base.points.at(-1)<project(v,plan,{gross:true}).paths[1].points.at(-1));
// Fixed tariffs independent of the runtime catalogue, with no withdrawals or monthly buys.
const onlyBroker=(c,id,k,patch={})=>{
 const x=profile(c,id,{capital:103000,net:1000,expense:1000,until:20,duration:30,...patch});
 const v={...x,exclusions:build(x,date).today.venuePool.filter(z=>z!==k)};
 const p=build(v,date);
 assert(p.ready,c+k);
 return {m:p.m,r:project(v,p)};
};
for(const [k,f] of Object.entries(expensesBook.funds)){
 assert(Number.isFinite(f.pct)&&f.pct>=0&&f.url.startsWith('https://'),k);
 if(f.type==='active')assert.equal(k,'SWB');
}
const {r:ib,m:invested}=onlyBroker('DE','DE','IB');
const ibFees=ib.paths[1].first;
const rates={VWCE:.14,EUNA:.1,EXS1:.16,X03G:.15};
const holdings=invested.pieces.filter(x=>x.broker);
const annual=holdings.reduce((n,x)=>n+x.value*rates[x.id]/100,0);
const trades=holdings.reduce((n,x)=>n+Math.max(3,x.value*.0005),0);
assert(Math.abs(ib.paths[1].debits[0]-annual/12-trades)<1e-8);
assert.equal(ibFees.trade,trades);
assert.equal(ibFees.account+ibFees.fx,0);
const hl=onlyBroker('GB','GB','HL').r.paths[1].first;
assert.equal(hl.custody,150);
assert.equal(hl.trade,4*6.95);
const ca=onlyBroker('CA','CA','TD',{capital:13000}).r.paths[1].first;
assert.equal(ca.account,50);
const foreign=onlyBroker('DE','DE','T212',{currency:'PLN',destination:'PL'}).r.paths[1].first;
assert(Math.abs(foreign.fx-97500*.0015)<1e-6);
assert.equal(foreign.account+foreign.trade,0);
for(const s of sim.paths){
 assert(Math.abs(s.debits.reduce((x,y)=>x+y,0)-s.costs.total)<.001);
 assert(Math.abs(s.costs.fund+s.costs.account+s.costs.custody+s.costs.trade+s.costs.fx-s.costs.total)<.001);
}
// With the upper FX tariff a UAE resident spending CAD runs out before the move.
// No sales, conversion or fund expenses can accrue on a depleted account.
const drawdown=profile('AE','RU',{...high,income:4,net:4004,expense:2075,capital:104384,until:0,duration:26,draw:427,destination:'FR',currency:'CAD'});
const net=project(drawdown,build(drawdown,date)),depleted=net.paths[1];
assert.equal(depleted.empty,237);
assert.equal(build({...drawdown,moving:true,future:'LT',moveDate:'2047-09'},date).stop,'move-amount');
assert(depleted.debits.slice(depleted.empty).every(n=>n===0));
assert.equal(net.maxDraw,353);
console.log('Brochure rules: annual averages, fees, concentration, local sleeves, broker regions, active fallback OK');

{
 // A first contribution is invested once. The reserve is part of wealth, never order cash.
 const first=profile('DE','DE',{...high,capital:3000,expense:1000,net:2500,until:20,duration:30});
 const {b,m,r}=build(first,date);
 assert.deepEqual([b.reserve,m.amount,m.add],[3000,0,1500]);
 assert.deepEqual([m.concentration.total,m.concentration.goal],[4500,900]);
 assert.equal(m.local,Math.min(60,r.stocks));
 assert.equal(m.concentration.stocks,m.local*15);
 assert.equal(m.world+m.local,r.stocks);
 assert.equal(m.pieces.reduce((a,z)=>a+z.value,0),0);
 assert(Math.abs(m.pieces.reduce((a,z)=>a+z.add,0)-1500)<.01);
 const tiny=build({...first,net:1100},date);
 assert(tiny.m.local<=tiny.r.stocks);
 const covered=build({...first,housing:1,homeValue:120000,outstanding:0},date);
 assert.equal(covered.m.local,0);
 const mortgage=build({...first,housing:1,homeValue:100375,outstanding:100000},date);
 assert.deepEqual([mortgage.m.concentration.goal,mortgage.m.local],[975,40]);
 assert(project(first,build(first,date)).modelAt(12).local<m.local);
 assert.equal(build({...first,goal:1,purchase:40000,duration:0,until:5},date).m.local,0);

 const local=project(first,build(first,date)).schedule.flatMap(z=>z.purchases).filter(p=>p.id==='EXS1');
 assert.equal(local.reduce((n,p)=>n+p.amount,0),4200,'Do not repeat the reserve in each deposit');
 for(const change of [{draw:3000},{goal:1,purchase:200000,duration:0,until:6},
                      {goal:1,purchase:100000,duration:0,until:6,net:1100}]){
  const v={...first,...change},p=project(v,build(v,date));
  for(const [key,n] of [['capital',p.shortfall.capital],['net',p.extra]]){
   const a={...v,[key]:v[key]+n},q=project(a,build(a,date));
   assert(q.paths[1].missing<=1e-8&&q.gap===0,key+' '+n+' must close the gap');
  }
 }
}

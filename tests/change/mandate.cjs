'use strict';
// T0.4. Independent acceptance rules, approved as 31.1–13, 16–17 and 19–25.
const assert=require('node:assert/strict');
const {profile,high,low,date,codes,write,audit}=require('./support.cjs');
const {build,project,offer,accessFor,strategy,guardrail}=require('../../dist/portfolio');
const {allocate}=require('../../dist/logic');
const floor=require('../fixtures/routes-v28.json');
const de=(patch={})=>profile('DE','DE',{duration:30,capital:303000,goal:0,...patch});
const checks=[],rejected=[];
function test(id,check){
 try{check();checks.push(id)}catch(e){rejected.push([id,e.stack.slice(0,320)])}
}
const p=v=>{const a=build(v,date);audit(v,a,true);return a};
const eq=(a,b)=>assert.deepEqual(a,b);
const first=de(),ref=p(first);
test('31.1–3 citizenship, residence and permits',()=>{
 const lt=(id,permit)=>profile('LT',id,{permit,duration:30});
 eq(build(lt('BY','none'),date).stop,'permit');
 assert(p(lt('BY+LT','none')).ready);
 eq(p(lt('BY+LT','none')).today.candidates.includes('IB'),false);
 assert(p(lt('RU','temporary')).today.candidates.includes('IB'));
 assert(!p(lt('RU','temporary')).today.candidates.includes('ING'));
 assert(ref.today.candidates.includes('ING'));
});
test('31.4 move and time',()=>{
 const m=de({moving:true,future:'US',moveDate:'2030-01'});
 const a=p(m),b=p({...m,moveDate:'2031-01'});
 eq(b.move-a.move,12);eq(a.future.access.residence,'US');
 assert(!a.future.available.includes('ING')&&b.future.amount!==a.future.amount);
});
test('31.5–6 destination, currency and pension horizon',()=>{
 const x=p(de({destination:'FR',currency:'EUR'}));
 assert(x.m.blocks.some(b=>b.id==='CAC'));
 assert(p(de({currency:'USD'})).m.blocks.some(b=>b.id==='AGGU'));
 eq([0,5,10,15,20,25].map(y=>strategy({...first,destination:'AU'},ref.r,12000*y,1000).target),[1,2,3,4,5,6]);
 eq([0,5,10,15,20,25].map(y=>strategy(first,ref.r,12000*y,1000).target),[1,2,2,3,4,4]);
});
test('31.7–9 net capital, housing and debt',()=>{
 eq(p(de({capital:24000})).m.target,1);
 const owned=eqty=>p(de({housing:1,capital:1000000-eqty,homeValue:eqty+50000,outstanding:50000}));
 for(const n of [0,50000,100000,150000,200000,300000]){
  const a=owned(n);eq(a.h.equity,n);
  assert(Math.abs(a.m.local*a.m.amount/100-Math.max(0,200000-n))<=a.m.amount*.00251);
  eq(a.m.concentration.home,n);
 }
 const v=de({housing:3,houseCountry:'DE',price:100000,down:20,cost:2,rate:3,term:20,net:5000,existing:0});
 const a=p(v),s=project(v,a);
 const annuity=80000*.0025/(1-Math.pow(1.0025,-240));
 eq(a.h.payment,Math.ceil(annuity));eq(a.h.liquid,278000);
 eq(s.modelAt(240).concentration.home,100000);
 assert(s.modelAt(12).concentration.home>20000);
});
function proof(v,a){
 audit(v,a,true);
 eq(a.r.stocks,allocate(v).stocks);
 for(const m of [a.m,a.future].filter(Boolean)){
  const w=m===a.m?v:{...v,country:v.future,living:v.future,permit:v.futurePermit,until:Math.max(0,v.until-a.move/12)};
  const x=accessFor(w);
  for(const z of m.pieces){
   if(z.deposit){assert(z.bank.url.startsWith('https://')&&z.bank.currency===w.currency);continue}
   if(!z.broker){eq(z.kind,'cash');continue}
   eq(m.accounts.find(acc=>acc.key===z.broker)?.rows.some(row=>row.id===z.id),true);
   const known=offer(w,x,z.broker,z.id);
   assert(known&&known.url===z.url&&known.fund.ticker===z.fund.ticker);
   assert((z.fund.isin||z.fund.identifier)&&(z.fund.venue||z.fund.type==='mutual'));
  }
  assert(m.accounts.length||m.pieces.some(z=>z.deposit));
 }
}
test('31.10–13 + 21 concrete plan',()=>{
 for(const level of [low,{},high]){
  const v=de(level),a=p(v);proof(v,a);
  eq(a.r.stocks,(a.r.vanguard[0]+a.r.schwab[0])/2);
 }
});
function outcome(v,s){
 let balance=s.principal,deficit=0;
 const plan=build(v,date);
 for(let i=1;i<=12*(v.until+v.duration);i++){
  const r=allocate({...v,until:Math.max(0,v.until-Math.floor((i-1)/12))});
  const flow=(i<=12*v.until?v.net-v.expense:-v.draw)-(i<=12*plan.h.term?plan.h.payment:0);
  balance=balance*Math.pow(1+(.04*r.stocks+.01*r.bonds)/100,1/12)+flow-s.paths[1].debits[i-1]-s.paths[1].idle[i-1];
  if(balance<0){deficit-=balance;balance=0}
  if(i%12===0)assert(Math.abs(balance-s.paths[1].points[i/12])<.001);
 }
 assert(Math.abs(s.paths[1].missing-deficit)<.001);
 if(!v.duration)eq(s.gap,Math.max(0,Math.ceil(v.purchase-balance-1e-8)));
 if(s.extra){assert(s.run(s.extra,s.draw).missing<1e-8);assert(s.run(s.extra,s.draw).value+1e-8>=s.purchase)}
 if(s.maxDraw)assert(s.run(0,s.maxDraw).missing<1e-8);
}
test('31.16–17 goal and correction',()=>{
 for(const v of [de({until:6,draw:12000}),de({until:0,draw:6000}),de({until:9,goal:1,duration:0,purchase:1200000})]){
  const s=project(v,p(v));outcome(v,s);assert(s.gap||s.paths[1].empty);
  if(v.until)assert(s.extra>0);
  assert(s.shortfall.capital>0);
 }
});
test('31.19 independent variation of every scored answer and funding decision',()=>{
 const fields=['holding','experience','bond','range','flight','tip','reaction','smooth','knowledge','appetite','owned','stock25','band','income'];
 const result=v=>{
  const x=build(v,date);if(!x.ready)return x.stop;
  return JSON.stringify([x.m.pieces.map(z=>[z.id,z.broker,z.value,z.add]),x.h.payment,x.b.reserve,x.future?.amount]);
 };
 for(const k of fields){
  let changed=false;
  for(const sample of [de(),de(low),de(high),de({knowledge:1,band:1}),de({until:6}),de({until:3}),de({until:11})]){
   const outcomes=new Set([low[k]??0,high[k]??4,sample[k]].map(x=>result({...sample,[k]:x})));
   if(outcomes.size>1){changed=true;break}
  }
  assert(changed,k);
 }
 for(const change of [{capital:298000},{expense:1500},{net:7000},{until:4},{currency:'USD'},{destination:'ES'},
  {housing:1,homeValue:80000},{exclusions:['IB']},{unavailable:['IB-VWCE']},{citizens:['BY']},{country:'LT'}])
   assert.notEqual(result(first),result({...first,...change}),JSON.stringify(change));
 const old={housing:1,homeValue:100000,outstanding:85000,oldRate:4,oldTerm:20};
 const compare=patch=>{const v=de({...old,...patch});return project(v,p(v)).modelAt(60).concentration.home};
 assert(compare({oldRate:0})>compare({}));assert(compare({oldTerm:15})>compare({}));
 const target=draw=>{const v=de({draw,until:3});return project(v,p(v)).extra};
 assert(target(9000)>target(4000));
});
test('31.20 blocked cases do not count as offers',()=>{
 const a=build(de({restricted:true}),date);assert(!a.ready&&a.stop&&!a.m&&!a.future);
});
test('31.22–23 approved coverage floor',()=>{
 let total=0,plans=0,stops=0;
 for(const country of codes){
  const row=floor.find(r=>r.where.split(' ').includes(country));
  const omitted=row?.omit.split(' ');
  for(const pass of codes){
   const v=profile(country,pass,{duration:30});
   const a=build(v,date);total++;
   if(row&&!omitted.includes(pass))assert(a.ready,country+'/'+pass+' '+a.stop);
   if(a.ready){proof(v,a);plans++}else{assert(a.stop&&!a.m);stops++}
  }
 }
 eq(total,249**2);eq(plans+stops,total);write('mandate-matrix',{total,plans,stops});
});
test('31.25 source and execution consistency',()=>{
 const mixed=profile('PL','PL',{duration:30,capital:720000});
 const z=p(mixed);proof(mixed,z);
 for(const a of z.m.accounts){
  assert(a.limit.cap>0&&a.limit.amount>0);
  for(const order of a.rows)assert(order.url.startsWith('https://')&&order.fund.venue);
 }
 eq(z.m.concentration.home,0);
 assert(z.m.blocked.broker<=z.m.blocked.jurisdiction);
});
test('31.24 damage detection',()=>{
 let count=0;
 for(const mutate of [a=>a.m.pieces[0].weight++,a=>a.m.pieces.find(z=>z.broker).fund.ticker='BAD',a=>a.m.accounts[0].protection.scheme='None',
 a=>a.m.pieces.find(z=>z.broker).url='https://invalid.invalid/',a=>a.m.accounts=[],a=>a.r.stocks++,a=>a.m.pieces[0].value++,a=>a.m.pieces[0].add++,a=>a.m.pieces.find(z=>z.broker).broker='X']){
  const a=structuredClone(ref);mutate(a);assert.throws(()=>proof(first,a));count++;
 }
 const s=project(first,ref);s.paths[1].points[1]+=1;assert.throws(()=>outcome(first,s));eq(count,9);
});
write('mandate',{checks,rejected});
assert.deepEqual(rejected,[]);
console.log('T0.4',checks.length,'groups passed, all 249 × 249 passport/residence combinations classified');

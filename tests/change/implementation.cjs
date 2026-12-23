'use strict';
const assert=require('node:assert/strict');
const {profile,date,low,high,audit}=require('./support.cjs');
const {build,project,expensesBook}=require('../../dist/portfolio');
function only(c,k,patch={}){
 const v=profile(c,c,{duration:30,...patch});
 v.exclusions=build(v,date).today.venuePool.filter(b=>k!==b);
 const p=build(v,date);audit(v,p,true);
 return project(v,p);
}
// Short purchases skip the Schwab tolerance section. Do not invent five answers to model a later purchase.
const exit=profile('CY','RU',{duration:0,until:1,purchase:300000});
for(const k of ['knowledge','appetite','owned','stock25','band'])delete exit[k];
assert.equal(project(exit,build(exit,date)).shortfall.delay,null);
// Even outright owners rebuild their domestic stock sleeve as liquid wealth grows.
const flat=profile('DE','DE',{duration:30,housing:1,homeValue:58000,capital:300000});
const timeline=project(flat,build(flat,date));
for(const year of [1,2,5,10]){
 const liquid=timeline.paths[1].points[year],m=timeline.modelAt(year*12);
 const target=(liquid+3000+58000)*.2;
 assert(Math.abs(58000+m.local*liquid/100-target)<=.00251*liquid);
}
const wide=build(profile('LT','RU',{capital:520000}),date);
assert.equal(wide.m.accounts.length,3);
assert(wide.m.accounts.every(a=>a.weight>5));
const narrow=build(profile('LT','RU',{capital:520000,until:4,duration:0}),date);
assert.equal(narrow.m.blocked.broker,50);
assert(!narrow.m.shared);
const india=profile('IN','IN',{duration:30,capital:3000000});
assert(build(india,date).m.pieces.some(z=>z.id==='FLIN'&&z.broker==='VF'));
assert(build({...india,unavailable:['VF-FLIN']},date).m.pieces.some(z=>z.id==='INDA'&&z.broker==='VF'));
assert.equal(build({...india,capital:40000000},date).stop,'india');
assert(!build({...india,citizens:['FR']},date).today.candidates.includes('VF'));
assert(!build(profile('PL','RU'),date).today.candidates.includes('XTBPL'));
assert(!build(profile('GB','RU'),date).today.candidates.includes('IEG'));
const xt=only('PL','XTBPL',{capital:2500000,net:1000});
assert(xt.paths[1].first.custody>0&&xt.paths[1].first.trade>0);
assert(xt.modelAt(0).blocks.some(b=>b.id==='ETFBTBSP'));
assert(!build(profile('US','CA',{duration:0,until:2,unavailable:require('./support.cjs').unavailableEtfs}),date).ready);
const hl=only('GB','HL',{net:1000,capital:103000});
assert.equal(hl.paths[1].first.custody,150);
assert.equal(hl.paths[1].first.account,0);
const stake=only('AU','STK',{capital:3200,net:1010});
assert(stake.paths[1].first.fx>=2*expensesBook.fx.rates.AUD/expensesBook.fx.rates.USD);
for(const [country,broker] of [['DE','IB'],['DE','ING'],['DE','T212'],['GB','HL'],['US','SCH']]){
 for(const net of [1050,1587,17000]){
  const sim=only(country,broker,{net,expense:1000,capital:303000});
  const m=sim.modelAt(0),schedule=sim.schedule.find(x=>x.key===broker);
  assert(schedule.every>=1&&schedule.every<=12);
  assert(schedule.purchases.length>=1&&schedule.purchases.some(z=>z.month<=12));
  assert(Math.abs(schedule.purchases.reduce((s,z)=>s+z.amount,0)-m.accounts[0].weight*m.add*.12)<.001);
  for(const z of schedule.purchases)assert(m.accounts[0].rows.some(r=>r.id===z.id));
  assert(schedule.fees<=schedule.monthly+.001);
  if(country==='DE'&&broker==='ING'&&net===1050)assert.equal(schedule.every,12);
  if(broker==='SCH')assert.equal(schedule.every,1);
 }
}
for(const [c,k] of [['IN','VF'],['GB','IEG']])assert.equal(only(c,k).modelAt(0).accounts[0].key,k);
for(const c of ['CZ','HU','DK','NZ']){
 const v=profile(c,c,{goal:1,until:2,duration:0,purchase:100000,...low});
 const a=build(v,date);audit(v,a,true);
 const z=a.m.pieces.find(z=>z.deposit);
 assert(z.bank.currency===v.currency&&z.bank.country===c&&z.bank.url.startsWith('https://'));
 assert.equal(a.m.short,true);
 assert.equal(project(v,a).initial[2],0);
 assert(!build({...v,duration:30},date).m.pieces.some(z=>z.deposit));
}
const v=profile('DE','DE',{duration:45,until:1,draw:5600});
const a=project(v,build(v,date));
assert(a.adaptive[1].changes.length>0&&a.adaptive[1].missing<a.paths[1].missing);
assert(a.shortfall.capital>0);
console.log('Annual purchases, custody, FX minimum, short deposits, new brokers and withdrawals OK');

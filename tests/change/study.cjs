'use strict';
const assert=require('node:assert/strict'),engine=require('../../dist/portfolio');
const {assess,distance,profiles,fees}=require('../../scripts/study.cjs');
const inputs=new Map([...profiles(true)].map(([key,v,slide])=>[key,[v,slide]]));
const run=id=>assess(engine,id,...inputs.get(id));
for(const c of ['CY','PL','LT']){
 for(const id of ['BY','RU']){
  const x=run('pair/'+c+'/'+id);
  assert(!x.stop);
  if(id==='BY'&&c!=='LT')assert.deepEqual(x.critical,['T212']);
  else assert(x.substitutes.length>0);
  for(const a of x.substitutes){
   assert(!a.via.includes(a.except)&&a.independent!==true);
   if(a.shared.length)assert.equal(a.independent,false);
  }
 }
}
assert.equal(run('pair/DE/IR').stop,'passport');
assert.equal(run('cross/PL/RU').stop,'cross');
assert.equal(run('pair/PL/BY').gap,null);
assert(run('model/836').gap>=0&&run('model/836').gap<20);
assert.equal(distance([{fund:{isin:'A'},weight:30},{fund:{isin:'A'},weight:20},{weight:50,kind:'cash'}],{A:70,B:30}),50);
assert(run('pair/DE/DE').options.length>0);
const b=engine.expensesBook,c={path:'brokers.T212.fx',before:.0015,after:.002};
const x=run('fx/DE/PL');
assert.equal(x.first.fx,146.25);
for(const invalid of [{...c,path:'brokers.__proto__.fx'},{...c,before:0},{...c,after:NaN}]){
 assert.throws(()=>fees(b,[c,invalid]));assert.equal(b.brokers.T212.fx,.0015);
}
fees(b,[c]);
try{const y=run('fx/DE/PL');assert.equal(y.first.fx-x.first.fx,48.75);assert.deepEqual(y.orders,x.orders)}
finally{b.brokers.T212.fx=c.before}
console.log('Подбор запасного брокера, пересечение хранения, отклонение от Rial, стоимость конвертации, неизменность входов OK');
// R153. An alternative can itself have two brokers with the same custodian.
const pl=run('pair/PL/PL'), backup=pl.substitutes.find(x=>x.except==='XTBPL');
assert.deepEqual(backup.within,[['IB','T212']]);
const risk=run('pair/PL/RU');
assert.deepEqual(risk.critical,[]);
assert.deepEqual(risk.commonFailures,[['IB','T212']]);
// R154. Include costs and legal entities after the move.
assert(run('move/KZ/RU').unknown.includes('EXP/custody'));
assert(run('move/KZ/RU').futureAccounts.some(a=>a[0]==='EXP'&&a[1]));
assert(run('move/DE/BY').options.every(a=>a.futureAccounts.length));
// R155. Reject a tariff the projection cannot simulate, even if its key exists.
assert.throws(()=>fees(b,[{path:'brokers.T212.custody',before:0,after:.02}]));
assert.throws(()=>fees(b,[{path:'brokers.T212.trade',before:0,after:1}]));
// R156. A bank deposit is not another broker.
const {profile,low}=require('./support.cjs');
const short=assess(engine,'short/PL',profile('PL','PL',{...low,until:1,duration:0}));
assert(!short.options.some(o=>o.broker==='T212'));
// R157. A single account and its otherwise viable backup share the same chain.
const joint=run('joint/MD/RU');
assert.deepEqual(joint.critical,[]);
assert.deepEqual(joint.commonFailures,[['IB','T212']]);

const copy=structuredClone(b);
fees(copy,[{path:'brokers.IB.trade.IE.min.EUR',before:3,after:4},
 {path:'brokers.TD.account.CAD.waivedIntroMonths',before:6,after:9}]);
assert.equal(copy.brokers.IB.trade.IE.min.EUR,4);
assert.equal(copy.brokers.TD.account.CAD.waivedIntroMonths,9);

'use strict';
const assert=require('node:assert/strict');
const {profile,high,audit,write,sum,units,supported}=require('./support.cjs');
const {euStates}=require('../../dist/logic');
const {listings}=require('../../dist/catalog');
const {build,project}=require('./plans.cjs');
const results={};
function run(id,fn){
 try{fn();results[id]=true}
 catch(error){console.error(id,error.message);results[id]=false;process.exitCode=1}
}
const us=profile('US','US',{exclusions:['FID','SCH','IB'],unavailable:['VBS-VT']});
const eu=profile('DE','DE',{destination:'US',unavailable:['IB','T212','ING'].flatMap(k=>['VWCE','VWCE_AS','VWRA','VWRP','FWRA','FWIA','SPYI'].map(id=>k+'-'+id))});
for(const [id,v,symbol,total] of [['R47-VTI',us,'VTI',[66,64,64]],['R47-VUAA',eu,'VUAA',[66.5,64,64]]]){
 run(id,()=>{
  for(const capital of [9500,95000,950000]){
   const person={...v,capital},p=build(person);
   audit(person,p,true);
   const orders=p.m.pieces.filter(z=>z.id===symbol);
   assert.equal(sum(orders,'weight'),total[[9500,95000,950000].indexOf(capital)]);
   for(const a of p.m.accounts)assert.equal(new Set(a.rows.map(z=>z.id)).size,a.rows.length,'Duplicate orders at '+a.key);
   assert.equal(p.m.blocks.filter(z=>z.id===symbol).length,1);
  }
 });
}
run('R61-regional-projection',()=>{
 for(const v of [us,eu]){
  const p=build(v),q=build({...v,unavailable:[]});
  // Combining orders for one symbol must not change the local risk exposure.
  assert.equal(q.m.local,20.5);
  assert.equal(p.m.local,q.m.local);
  const first=project(v,p,{gross:true}),second=project(v,q,{gross:true});
  assert.deepEqual(first.paths,second.paths);
  assert.notEqual(project(v,p).paths[1].costs.fund,project(v,q).paths[1].costs.fund);
 }
});
run('R48-optional-local',()=>{
 for(const patch of [{capital:3003,net:1000},{capital:3000,net:1003}]){
  const v=profile('DE','DE',patch),p=build(v);
  audit(v,p,true);
  assert.deepEqual(p.m.blocks.filter(z=>z.id).map(z=>z.id),['VWCE','EUNA']);
  assert.deepEqual(p.m.pieces.filter(z=>z.id).map(z=>z.value+z.add).sort(),[1,2]);
 }
 assert.equal(build(profile('DE','DE',{capital:3001,net:1000})).stop,'amount');
 const standard=build(profile('DE','DE'));
 assert(standard.m.blocks.some(z=>z.id==='EXS1'&&z.weight===20.5));
});
run('R60-PL-BY-regional',()=>{
 // All three regional funds together can substitute for a single world ETF.
 const trio=['VUAA','EXUS','IS3N'];
 const unavailable=Object.keys(listings).filter(k=>!trio.includes(k)).map(k=>'T212-'+k);
 const v=profile('PL','BY',{...high,unavailable}),p=build(v);
 audit(v,p,true);
 assert.deepEqual(p.m.blocks.filter(z=>z.id).map(z=>z.id),trio);
 assert.deepEqual([p.r.stocks,p.r.bonds,p.r.cash],[97.5,0,2.5]);
 for(const id of trio)assert(build({...v,unavailable:unavailable.concat('T212-'+id)}).stop);
 assert(build({...v,...profile('PL','BY')}).stop,'Do not skip mandatory bonds');
});
run('country-currency-horizon',()=>{
 const stats={plans:0,stops:0,countries:0};
 for(const c of [...euStates,'US','NZ',...Object.keys(Object.assign({},...Object.values(require('../fixtures/international.json')))),'NO','LI','IS']){
  stats.countries++;
  for(const id of ['BY','RU',c])for(const currency of new Set(['EUR','GBP','CHF','USD','AED','JPY',units[c]]))
   for(const until of [1,4,10,20]){
    const v=profile(c,id,{currency,until}),p=build(v);
    audit(v,p,supported(v));
    stats[p.ready?'plans':'stops']++;
   }
 }
 write('currencies16',stats);
 console.log('Currency and horizon sweep',stats);
});
write('audit16',results);
console.log(results);

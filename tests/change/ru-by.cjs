'use strict';
// Dedicated, offline release gate. Never take the list of expected countries or orders from the router.
const assert=require('node:assert/strict');
const {build}=require('./plans.cjs');
const {euStates}=require('../../dist/logic.js');
const {EU,FVEY}=require('../fixtures/regions.json');
const {brokers,weights,orders:orderBook}=require('../fixtures/ru-by.json');
const countries={...EU,...FVEY};
const reference=(book,c)=>typeof book[c]==='string'?book[book[c]]:book[c];
assert.equal(Object.keys(EU).length,27);
assert.deepEqual(Object.keys(EU).sort(),[...euStates].sort());
assert.deepEqual(Object.keys(FVEY).sort(),['AU','CA','GB','NZ','US']);
assert.equal(Object.keys(countries).length,32);
const {base,low,high,audit,date,supported,write,remember}=require('./support.cjs');
const modes={long:{},high,short:{until:4,duration:0},home:{housing:1},cautious:low};
const ids=['RU','BY','RU+BY','BY+RU'];
const missing=new Set(),results=[],problems=[];
let cases=0,orders=0;
function documents(country,pass){
 const local=pass.split('+'),eu=country in EU;
 const variants=eu?['temporary','permanent','none',''].map(s=>[local,s,s||'unknown']):[[local,'','outside']];
 // A local passport in either position must override a stale EU document answer.
 return [...variants,[[...local,country],'none',eu?'citizen':'outside'],[[country,...local],'',eu?'citizen':'outside']];
}
let success=0;
// R65. The aggregate plan count cannot detect a substituted broker or a missing holding.
function verifyBaseline(country,pass,accounts,stop){
 const context=country+'/'+pass, expected=(brokers[country]??brokers.defaultEU)[pass];
 assert.deepEqual((accounts||[]).map(a=>a.key),expected,context+' brokers');
 if(!expected.length){assert.equal(accounts,null,context+' stop');assert.equal(stop,'country',context);return}
 const specific=reference(orderBook,country)?.[pass];
 if(specific){
  assert.deepEqual(Object.fromEntries(accounts.map(a=>[a.key,Object.fromEntries(a.rows.map(z=>[z.id,z.weight]))])),specific,context);
  return;
 }
 const mix=reference(weights,country)??weights.defaultEU;
 for(const [i,account] of accounts.entries()){
  const actual=Object.fromEntries(account.rows.map(row=>[row.id,row.weight]));
  const target=Object.fromEntries(Object.entries(mix).map(([id,w])=>{
   const first=Math.floor(w)/2;
   return [id,accounts.length===1?w:i===0?first:w-first];
  }));
  assert.deepEqual(actual,target,context+' '+account.key);
 }
}
function check(v){
 const p=build(v,date);
 audit(v,p,supported(v));
 if(!p.ready)return {accounts:null,stop:p.stop};
 success++;orders+=p.m.accounts.flatMap(a=>a.rows).length;
 const accounts=p.m.accounts.map(a=>({key:a.key,rows:a.rows.map(({id,weight,value,add,proof,url})=>({id,weight,value,add,proof,url}))}));
 return {accounts};
}
for(const [country,currency] of Object.entries(countries)){
 const plans={};
 for(const pass of ids){
  const first=cases;
  for(const [citizens,permit,status] of documents(country,pass)){
   for(const capital of [3000,95000,520000])for(const [mode,patch] of Object.entries(modes)){
    const v={...base,country,destination:country,currency,citizens,permit,capital,...patch};
    const key=[country,citizens.join('+'),'',mode,country,currency,'',permit,capital].join('/');
    try{
     const {accounts,stop}=check(v);
     if(mode==='long'&&capital===95000&&citizens.length===pass.split('+').length&&status===(country in EU?'temporary':'outside')){
      if(pass.length===2)verifyBaseline(country,pass,accounts,stop);
      plans[pass]=accounts;
     }
     cases++;
    }catch(error){missing.add(key);problems.push([key,error.message.slice(0,320)])}
   }
  }
  results.push({country,currency,pass,cases:cases-first,accounts:plans[pass]});
 }
 if(plans['RU+BY']&&plans['BY+RU'])assert.deepEqual(plans['RU+BY'],plans['BY+RU'],country+' passport order');
}
if(missing.size)remember(missing);
assert.equal(problems.length,0,JSON.stringify(problems.slice(0,3)));
const baseline=results.filter(x=>x.pass.length===2);
const rows=baseline.flatMap(x=>(x.accounts||[]).flatMap(a=>a.rows));
const summary={cases,success,stopped:cases-success,orders,baseline:baseline.length,complete:baseline.filter(x=>x.accounts).length,rows:rows.length};
console.log('RU + BY',summary);
assert.equal(cases,10620);assert.equal(baseline.length,64);assert.equal(summary.complete,64);
assert(rows.length>0&&rows.every(x=>x.url&&!['market','enquiry','quote','comparison'].includes(x.proof)));
write('ru-by',{summary,results,problems});

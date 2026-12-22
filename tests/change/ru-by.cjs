'use strict';
// Dedicated, offline release gate. Never take the list of expected countries or orders from the router.
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const {build,project,markets}=require('../../dist/portfolio.js');
const {euStates}=require('../../dist/logic.js');
const {EU,FVEY,brokers,weights}=require('../fixtures/ru-by.json');
const catalog=require('../fixtures/instruments.json');
const countries={...EU,...FVEY};
assert.equal(Object.keys(EU).length,27);
assert.deepEqual(Object.keys(EU).sort(),[...euStates].sort());
assert.deepEqual(Object.keys(FVEY).sort(),['AU','CA','GB','NZ','US']);
assert.equal(Object.keys(countries).length,32);
const {base,low,high,audit,date,supported,write}=require('./support.cjs');
const modes={long:[{}],high:[high],short:[{until:4,duration:0}],home:[{housing:1}],cautious:[low]};
const ids=['RU','BY','RU+BY','BY+RU'];
const sum=(rows,field)=>rows.reduce((s,x)=>s+x[field],0);
const missing=new Set(),results=[],problems=[];
let cases=0,orders=0;
function documents(country,pass){
 const local=pass.split('+'),eu=country in EU;
 const variants=eu?['temporary','permanent','none',''].map(s=>[local,s,s||'unknown']):[[local,'','outside']];
 // A local passport in either position must override a stale EU document answer.
 return [...variants,[[...local,country],'none',eu?'citizen':'outside'],[[country,...local],'',eu?'citizen':'outside']];
}
let success=0;
function check(v,status,mode,key){
 const p=build(v,date);
 try{audit(v,p,supported(v))}catch(e){missing.add(key);throw e}
 if(!p.ready)return null;
 success++;orders+=p.m.accounts.flatMap(a=>a.rows).length;
 return p.m.accounts.map(a=>({key:a.key,rows:a.rows.map(({id,weight,value,add,proof,url})=>({id,weight,value,add,proof,url}))}));
}
for(const [country,currency] of Object.entries(countries)){
 const plans={};
 for(const pass of ids){
  const first=cases;
  for(const [citizens,permit,status] of documents(country,pass)){
   for(const capital of [3000,95000,520000])for(const [mode,[patch]] of Object.entries(modes)){
    const v={...base,country,destination:country,currency,citizens,permit,capital,...patch};
    const key=[country,citizens.join('+'),'',mode,country,currency,'',permit,capital].join('/');
    try{
     const accounts=check(v,status,mode,key);
     if(mode==='long'&&capital===95000&&citizens.length===pass.split('+').length&&status===(country in EU?'temporary':'outside'))plans[pass]=accounts;
     cases++;
    }catch(error){problems.push([key,error.message.slice(0,320)])}
   }
  }
  results.push({country,currency,pass,cases:cases-first,accounts:plans[pass]});
 }
 if(plans['RU+BY']&&plans['BY+RU'])assert.deepEqual(plans['RU+BY'],plans['BY+RU'],country+' passport order');
}
if(missing.size){
 const file=process.env.RA_FAILURES||path.join(__dirname,'../fixtures/country-regressions.json');
 const previous=JSON.parse(fs.readFileSync(file));
 fs.writeFileSync(file,JSON.stringify([...new Set([...previous,...missing])].sort(),null,1)+'\n');
}
const baseline=results.filter(x=>x.pass.length===2);
const rows=baseline.flatMap(x=>(x.accounts||[]).flatMap(a=>a.rows));
const summary={cases,success,stopped:cases-success,orders,baseline:baseline.length,complete:baseline.filter(x=>x.accounts).length,rows:rows.length};
console.log('RU + BY',summary);
assert.equal(cases,10620);assert.equal(baseline.length,64);assert.equal(summary.complete,57);
assert.equal(problems.length,0,JSON.stringify(problems.slice(0,3)));
assert(rows.length>0&&rows.every(x=>x.url&&!['market','enquiry','quote','comparison'].includes(x.proof)));
write('ru-by',{summary,results,problems});

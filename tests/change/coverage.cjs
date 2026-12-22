'use strict';
// A matching route must be present in the visible model. An application for access is not approval.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const {build,markets}=require('../../dist/portfolio.js'),{listings}=require('../../dist/catalog.js');
const read=k=>vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../../dist/'+k[0]+'.js'),'utf8')+'\n'+k[1]);
const codes=read(['content','regions']),units=read(['geography','units']);
const states='AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE AU CA NZ GB US'.split(' ');
assert.equal(new Set(states).size,32);
const saved=path.join(__dirname,'../fixtures/country-regressions.json');
const failures=new Map(),fixed=fs.existsSync(saved)?JSON.parse(fs.readFileSync(saved)):[],seen=new Set();
const {base,audit,low,high,supported,write,date}=require('./support.cjs');
const status={};let total=0,orders=0,funded=0;
function run(key){
 if(seen.has(key))return;
 seen.add(key);
 const [country,pass,living,scenario='long',dest,currency,future,permit,capital]=key.split('/');
 const citizens=pass.split('+'),destination=dest||future||country;
 const v={country,citizens,living,destination,currency:currency||units[destination],income:0,capital:95000,net:3000,monthly:2000,expense:1000,until:20,duration:25,draw:1000,tolerance:4,reaction:2,experience:2,bond:2,housing:0};
 if(capital){v.capital=Number(capital);v.permit=permit;delete v.monthly}
 if(scenario==='altShort')Object.assign(v,{until:4,duration:0,unavailable:['T212-IBGS']});
 if(scenario==='altAmsterdam')Object.assign(v,{until:4,duration:0,unavailable:['T212-IBGS_AS']});
 if(scenario==='altSwiss')Object.assign(v,{unavailable:['T212-XSMI']});
 if(scenario==='altSix')v.unavailable=Object.keys(markets).map(k=>k+'-CHSPI');
 if(scenario==='home')v.housing=1;
 if(scenario==='high')Object.assign(v,{tolerance:5,reaction:3});
 if(scenario==='cautious')Object.assign(v,{tolerance:1,reaction:0,experience:0});
 if(scenario==='short')Object.assign(v,{until:4,duration:0});
 if(scenario==='bonds')Object.assign(v,{until:5,duration:2,tolerance:1,reaction:0,experience:0,bond:2});
 if(scenario==='move'||scenario==='near')Object.assign(v,{future,moving:true,moveDate:'2027-07'});
 if(scenario==='near')Object.assign(v,{until:4,duration:0});
 if(scenario==='check')v.us=true;
 if(scenario==='fi')Object.assign(v,{until:0,duration:60,capital:420000,monthly:0,draw:1000,net:0,income:3});
 if(scenario==='altEUR'||scenario==='altAll'||scenario==='altIndex'){
  const disabled=['EUNA','VWCE',...(scenario==='altIndex'?['FWRA']:[]),...(scenario!=='altEUR'?['VWCE_AS','VWRA','VWRP','AGGH']:[])];
  v.unavailable=Object.keys(markets).flatMap(k=>disabled.map(id=>k+'-'+id));
 }
 if(scenario==='monthly')v.capital=3000;
 Object.assign(v,{...base,...v});
 if(scenario==='high')Object.assign(v,high);
 if(['bonds','cautious'].includes(scenario))Object.assign(v,low);
 if(capital)v.permit=permit;
 try{
  const p=build(v,date);
  const known=supported(v)&&(!living||living===country)&&(!v.moving||supported(v,future,v.futurePermit));
  audit(v,p,known);
  if(p.ready){
   funded++;for(const m of [p.m,p.future].filter(Boolean)){total++;orders+=m.accounts.flatMap(a=>a.rows).length}
  }else status[p.stop]=(status[p.stop]||0)+1;
 }catch(e){failures.set(key,e.message.slice(0,200))}
}
for(const key of fixed)run(key);
// A quote rejected on one market can still have another listing or an alternative fund.
for(const c of states)if(!['US','AU','NZ','CA'].includes(c)){
 for(const pass of ['RU','BY','RU+BY']){
  run([c,pass,'','altShort',c,'EUR'].join('/'));
  run([c,pass,'','altAmsterdam',c,'EUR'].join('/'));
  run([c,pass,'','altSwiss','CH','CHF'].join('/'));
  run([c,pass,'','altSix','CH','CHF'].join('/'));
 }
}
for(const c of states){
 if(!['US','AU','NZ','CA'].includes(c)){
  for(const id of [c,'RU','RU+'+c,'BY','IN','UA','RU+BY','BR'])for(const mode of ['altEUR','altAll','altIndex'])run([c,id,'',mode,c,'EUR'].join('/'));
 }
 for(const id of ['RU','RU+'+c,'RU+US','RU+BY','RU+DE','BR','IN','UA','CN','KZ','IL','TR','AM']){
  for(const mode of ['monthly','bonds','fi','long','short'])run([c,id,'',mode].join('/'));
 }
 for(const id of codes)for(const mode of ['long','short']){
  run([c,id,'',mode].join('/'));
  if(id!=='RU')run([c,'RU+'+id,'',mode].join('/'));
 }
 for(const id of ['US','RU','BY',c]){
  for(const mode of ['bonds','monthly'])run([c,id,'',mode].join('/'));
  run([c,c+'+'+id,'','long'].join('/'));
 }
 for(const id of ['BY+US','BY','RU',c]){
  for(const mode of ['fi','check','short','long'])run([c,id,'',mode].join('/'));
  for(const curr of ['CHF','USD','GBP','CZK','EUR'])for(const mode of ['long','short'])run([c,id,'',mode,c,curr].join('/'));
 }
 // Different citizenships and spending markets can leave just one viable venue.
 for(const id of ['BY','RU','US','BY+US',c]){
  for(const d of ['CH','JP','BR','IN','AE','RU','MULTI'])for(const mode of ['long','short'])run([c,id,'',mode,d,units[d]||'USD'].join('/'));
 }
 for(const other of states){
  if(other!==c)for(const id of ['RU','BY','US','BY+US',c])for(const mode of ['near','move'])run([c,id,'',mode,'','',other].join('/'));
  for(const id of ['BY','US','RU'])for(const mode of ['long','short'])run([c,id,'',mode,other,units[other]].join('/'));
  run([c,other,other,'long'].join('/'));
  if(c!==other)run([c,c,'','move','','',other].join('/'));
  run([c,c,'','long',other,units[other]].join('/'));
 }
}
for(const v of ['LT/RU+BY/DE/long','DE/DE+RU/DE/long','BE/BY//long','NZ/RU//long','LT/US/DE/long','CY/RU//check','ES/RU+ES//long','DE/RU//long/DE/USD','US/DE/DE/long','PL/BY//short','BE/BY//bonds','DE/DE//long/RU/RUB'])run(v);
if(failures.size){
 // Hooks build in a temporary directory, so write new failures back to the working repository.
 const file=process.env.RA_FAILURES||saved;
 const keys=fs.existsSync(file)?JSON.parse(fs.readFileSync(file)):[];
 fs.writeFileSync(file,JSON.stringify([...new Set([...keys,...fixed,...failures.keys()])].sort(),null,1)+'\n');
 console.error('First missed fixtures',Array.from(failures).slice(0,6));
 throw Error(failures.size+' broken combinations persisted in country-regressions.json');
}
const summary={jurisdictions:states.length,passports:codes.length,cases:seen.size,plans:funded,stopped:seen.size-funded,portfolios:total,orders,status,saved:fixed.length};
assert.equal(seen.size,funded+Object.values(status).reduce((a,b)=>a+b,0));
console.log('EU + FVEY',summary);write('coverage',summary);

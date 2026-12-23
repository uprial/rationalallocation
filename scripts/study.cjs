'use strict';
// Compute a research snapshot using exactly the production planner. No external
// facts are injected into eligibility. Only offline, synthetic profiles enter here.
const {createHash}=require('node:crypto');
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {profile,date,codes,high}=require('../tests/change/support.cjs');
const models=require('../data/rial/model-portfolios.json');
const {EU,FVEY,postSoviet}=require('../tests/fixtures/regions.json');
const money=x=>Math.round(x*100)/100;
function distance(pieces,target){
 const delta={...target};
 for(const p of pieces){
  const key=p.fund?.isin||p.id||p.kind;
  delta[key]=(delta[key]||0)-p.weight;
 }
 return money(Object.values(delta).reduce((sum,x)=>sum+Math.abs(x),0)/2);
}
function* profiles(focus=false){
 const countries=focus?['PL','CY','LT','DE','BE','KZ','AM','CA','GB','US','AU','NZ','AE','RU','BY']:codes;
 for(const c of countries)for(const id of focus?new Set([c,'RU','BY','IR','US']):codes)
  yield ['pair/'+c+'/'+id,profile(c,id,{duration:30,permit:'permanent'})];
 // Additional tests do not inflate the single-passport matrix.
 for(const c of new Set([...Object.keys(EU),...Object.keys(FVEY),...postSoviet,'AE'])){
  for(const id of ['RU','BY']){
   yield ['temporary/'+c+'/'+id,profile(c,id,{duration:30,permit:'temporary'})];
   yield ['joint/'+c+'/'+id,profile(c,id+'+FR',{duration:45,permit:'permanent'})];
  }
 }
 for(const [c,id,dest] of [['LT','BY','PL'],['PL','RU','CY'],['KZ','RU','AE'],['DE','BY','LT']]){
  yield ['move/'+c+'/'+id,profile(c,id,{duration:30,permit:'permanent',futurePermit:'permanent',
   moving:true,moveDate:'2030-01',future:dest})];
  yield ['cross/'+c+'/'+id,profile(c,id,{duration:30,living:dest})];
 }
 // Same questions and cases as tests/change/rial.cjs. Measure literal ISIN
 // distance only on the matching cases, never on an arbitrary country.
 const base={duration:30,capital:24000,until:25,tolerance:5,reaction:3};
 for(const [c,id,slide,patch] of [
  ['LT','LT',836,{}],['DE','DE',840,{until:30,reaction:2}],
  ['BY','CH',838,{until:30,destination:'MULTI',currency:'USD'}],
  ['RU','RU',843,{until:10,capital:6000000,expense:100000,net:140000,reaction:2,tolerance:4}],
  ['LT','LT',846,{income:3,housing:1,capital:540000,until:0,duration:60,net:0,currency:'USD',destination:'MULTI',tolerance:4,reaction:2}]
 ])yield ['model/'+slide,profile(c,id,{...base,...patch}),slide];
 yield ['fx/DE/PL',profile('DE','DE',{...base,until:20,net:1000,expense:1000,capital:103000,
  destination:'PL',currency:'PLN',exclusions:['IB','LY','ING']})];
 yield ['growth/DE',profile('DE','DE',{...high,capital:300000,net:4250,expense:2000,draw:2000,until:20,duration:60})];
}
function describe(engine,v,p,model){
 const {m}=p;
 const orders=m.pieces.filter(z=>z.broker);
 assert((orders.length||m.pieces.some(z=>z.deposit))&&orders.every(z=>z.url&&engine.offer(v,p.today,z.broker,z.id)));
 const missing=new Set();
 for(const stage of [m,p.future].filter(Boolean))for(const z of stage.pieces.filter(z=>z.broker)){
  const base=engine.expensesBook.brokers[z.broker],tariff=base.byResidence?.[stage.access.residence]||base;
  if(base.custody==null)missing.add(z.broker+'/custody');
  if(tariff.fx==null&&v.currency!==(z.fund.ccy==='GBX'?'GBP':z.fund.ccy))missing.add(z.broker+'/fx');
 }
 const costs=engine.project(v,p).paths[1];
 const split=t=>Object.fromEntries(Object.entries(t).map(([k,x])=>{assert(Number.isFinite(x));return [k,money(x)]}));
 const accounts=stage=>stage.accounts.map(a=>[a.key,a.protection.name,a.protection.scheme]);
 const compact=m=>m.pieces.filter(z=>z.broker).map(z=>[z.broker,z.id,z.fund.isin,z.weight,z.value,z.add]);
 return {accounts:accounts(m),futureAccounts:p.future?accounts(p.future):[],
  futureCommon:p.future?.custody.risks||[],orders:compact(m),future:p.future?compact(p.future):[],unknown:[...missing].sort(),
  first:split(costs.first),total:split(costs.costs),gap:model?distance(m.pieces,model):null,
  common:m.custody.risks,independent:m.custody.independent};
}
function assess(engine,id,v,slide){
 const p=engine.build(v,date);
 const input=createHash('sha256').update(JSON.stringify([v,date.getTime(),slide])).digest('hex');
 const row={id,input,country:v.country,citizens:v.citizens,currency:v.currency,slide,stop:p.stop||null};
 if(!p.ready){assert(p.stop);return row}
 const target=slide&&models.find(x=>x.slide===slide).percentByISIN;
 const main=describe(engine,v,p,target);
 const critical=[],substitutes=[],options=[];
 // Do not mistake a second broker on a partial allocation for an executable alternative.
 const allKeys=m=>m.accounts.map(a=>a.key);
 const portfolioKeys=x=>[...new Set([x.m,x.future].filter(Boolean).flatMap(allKeys))];
 const exclude=keys=>engine.build({...v,exclusions:[...new Set([...(v.exclusions||[]),...keys])]},date);
 for(const k of portfolioKeys(p)){
  const alt=exclude([k]);
  if(!alt.ready){critical.push(k);continue}
  const keys=portfolioKeys(alt);
  if(!keys.length){critical.push(k);continue}
  assert(!keys.includes(k));
  const common=engine.register.overlaps.filter(pair=>pair.includes(k)&&keys.some(b=>pair.includes(b)));
  const within=engine.register.overlaps.filter(pair=>pair.every(b=>keys.includes(b)));
  substitutes.push({except:k,via:keys,shared:common,within,independent:common.length||within.length?false:null});
 }
 const reachable=new Set([...portfolioKeys(p),...substitutes.flatMap(x=>x.via)]);
 const commonFailures=engine.register.overlaps.filter(pair=>{
  if(!pair.some(k=>portfolioKeys(p).includes(k))||!pair.every(k=>reachable.has(k)))return false;
  const alternative=exclude(pair);
  return !alternative.ready||!portfolioKeys(alternative).length;
 });
 // For each actually eligible account, compare single-account plans, including
 // alternatives with a different fund and ordinary funds, under the same answers.
 for(const k of p.today.candidates){
  const test={...v,exclusions:[...new Set([...(v.exclusions||[]),...p.today.candidates.filter(x=>x!==k)])]};
  const other=engine.build(test,date);
  if(!other.ready||!other.m.accounts.length)continue;
  const alt=describe(engine,test,other,target);
  assert(alt.accounts.length===1&&alt.accounts[0][0]===k);
  if(main.accounts.length===1&&main.accounts[0][0]===k)continue;
  const instruments=new Set(main.orders.map(z=>z[2]||z[1]));
  const kind=other.m.pieces.some(z=>z.fund?.type==='mutual')?'mutual':
   alt.orders.every(z=>instruments.has(z[2]||z[1]))&&instruments.size===new Set(alt.orders.map(z=>z[2]||z[1])).size?'same':'etf';
  options.push({broker:k,kind,orders:alt.orders,futureAccounts:alt.futureAccounts,future:alt.future,unknown:alt.unknown,first:alt.first.total,total:alt.total.total,gap:alt.gap});
 }
 return {...row,...main,critical,commonFailures,substitutes,options};
}
// A reviewed rate can be tried in this isolated process without touching source files.
function fees(book,changes){
 const seen=new Set(),pending=[];
 for(const {path:key,before,after} of changes){
  assert.match(key,/^brokers\.(?:(?:T212|LY|IB|XTBPL)\.fx|(?:SCH|EXP)\.fx\.upper|XTBPL\.custody\.(?:pct|freeEUR)|ING\.trade\.EUR\.(?:flat|venueExtra|pct|cap)|HL\.(?:custody\.GBP\.ETF\.(?:pct|monthCap)|trade\.GBP\.(?:ETF|mutual))|TD\.account\.CAD\.(?:quarterly|belowBalance|waivedIfMonthlyPreauthorizedAtLeast|waivedIntroMonths)|IB\.trade\.IE\.(?:pct|min\.EUR))$/);
  let holder=book;
  const parts=key.split('.'),last=parts.pop();
  for(const part of parts){assert(Object.hasOwn(holder,part));holder=holder[part]}
  assert(Object.hasOwn(holder,last)&&holder[last]===before&&Number.isFinite(before));
  assert(Number.isFinite(after)&&after>=0&&!seen.has(key));
  seen.add(key);pending.push(()=>{holder[last]=after});
 }
 for(const apply of pending)apply();
}
if(require.main===module){
 const [dir,out,mode,rateFile]=process.argv.slice(2);
 const engine=require(path.resolve(dir,'portfolio.js'));
 if(rateFile)fees(engine.expensesBook,JSON.parse(fs.readFileSync(rateFile)).changes);
 const file=fs.openSync(out,'wx');
 let n=0;
 try{
  for(const [id,v,slide] of profiles(mode==='focus')){
   const record=assess(engine,id,v,slide);
   fs.writeSync(file,JSON.stringify(record)+'\n');
   n++;
  }
 }finally{fs.closeSync(file)}
 console.log('Исследование, анкет',n);
}
module.exports={distance,profiles,assess,fees};

'use strict';
// Boundaries are the documented ID, not a row count. Never derive reference weights from this file.
const assert=require('node:assert/strict');
const geo=require('../../dist/geography');
const {fundCatalogue,refs,listings}=require('../../dist/catalog');
const {register,fundRules,accessFor}=require('../../dist/portfolio');
const {accountBook}=require('../../dist/accounts');
const {profile}=require('./support.cjs');
function distinct(rows,key,label){
 const seen=new Set();
 for(const row of rows){
  const k=key(row);assert(k&&!seen.has(k),label+' duplicate or empty '+k);seen.add(k);
 }
}
assert.throws(()=>distinct(['a','a'],x=>x,'control'),/duplicate/);
const sources=Object.values(geo.sourceBook).flatMap(Object.values);
distinct(sources.filter(x=>!x.startsWith('$')),x=>x,'URL');
for(const s of sources)assert.match(geo.resolveSource(s),/^https:\/\//);
assert.equal(Object.keys(geo.sourceBook.banks).length,new Set([accountBook.source,accountBook.matrixUrl,...Object.values(accountBook.banks).flat().map(x=>x[1])].filter(url=>Object.values(geo.sourceBook.banks).includes(url))).size);
const {funds,classes}=fundCatalogue;
assert.deepEqual(new Set(Object.keys(funds)),new Set(Object.values(classes).map(c=>c.fund)));
assert.deepEqual(new Set(Object.keys(classes)),new Set(Object.values(listings).map(l=>l.isin)));
distinct(Object.values(listings),r=>[r.isin,r.venue,r.ticker,r.ccy].join('/'),'listing');
distinct(Object.values(register.entities),f=>f.code,'entity');
distinct(Object.values(register.markets),m=>m.name,'broker');
distinct(Object.values(register.mutual),f=>f.identifier,'mutual');
for(const m of Object.values(register.markets))distinct(m.venues,k=>k,'venue');
for(const id of Object.keys(register.providers))assert(register.markets[register.providers[id]]);
const reached=new Set();
for(const c of geo.regions){
 const route=register.eligible(c,[c]);
 distinct(route,k=>k,'opening '+c);
 for(const k of route){
  assert(register.markets[k]);reached.add(register.entity(k,c).code);
 }
}
assert.deepEqual(reached,new Set(Object.values(register.entities).map(x=>x.code)));
const checkList=ids=>{
 distinct(ids,k=>k,'fund priority');
 for(const k of ids)assert(listings[k]||register.mutual[k],k);
};
for(const [family,r] of Object.entries(fundRules)){
 for(const ids of [r.world,...Object.values(r.short),...Object.values(r.long)])checkList(ids);
 for(const group of [...(r.regional.length?[r.regional]:[]),...r.mutual]){
  checkList(group.map(x=>x[0]));assert.equal(group.reduce((sum,z)=>sum+z[1],0),100);
 }
 for(const id of Object.values(r.local).flat())assert(listings[id],id);
 // Adding an eligible listing to a sleeve must also make it visible to the early gate.
 for(const id of r.world)assert(r.entry.includes(id)&&r.equity.includes(id),family+' '+id);
 for(const id of Object.values(r.short).flat())assert(r.entry.includes(id)&&r.shortFunds.includes(id));
}
for(const {proof,quote,src} of Object.values(listings))for(const id of [proof,quote,src].filter(Boolean))assert(refs[id],id);
for(const c of ['CY','LT','PL','US','AU','NZ','BE']){
 const v=profile(c,'RU'),copy=structuredClone(v);
 assert.deepEqual(accessFor(v),accessFor(copy));assert.deepEqual(v,copy);
}
console.log('Reference integrity OK');

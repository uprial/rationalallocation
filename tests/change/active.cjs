'use strict';
// R89–R94. Independent of published coverage counts and industry search results.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {profile,date,write}=require('./support.cjs');
const {build,accessFor,offer,register,markets}=require('../../dist/portfolio');
const {listings}=require('../../dist/catalog');
const read=n=>fs.readFileSync(path.join(__dirname,'../../dist',n+'.js'),'utf8');
const ui=['app','plan-view','export','country'].map(read).join('\n');
// CHF transaction currency is different from the presence of a hedge.
for(const lang of [0,1]){
 const label=require('node:vm').runInNewContext(read('plan-view')+'\nblockName',
  {window:{addEventListener(){}},t:(...texts)=>texts[lang],placeName:()=>'',countryName:()=>''});
 for(const id of ['IBTC','VAGX'])assert.match(label({id,kind:'bonds'},{blocks:[]}),lang?/hedged to CHF/i:/хедж CHF/i);
 assert.doesNotMatch(label({id:'VWRA_CH',kind:'world'},{blocks:[]}),/хедж|hedge/i);
}
const handlers=[...ui.matchAll(/case '(\w+)':/g)].map(m=>m[1]);
const controls=new Set([...ui.matchAll(/(?:button\(['"]|data-act=["'])(\w+)/g)].map(m=>m[1]));
assert.deepEqual(handlers.filter(n=>!controls.has(n)),[],'No click handler without a control');
assert(!/\b(?:noETF|multiTax)\b|\bv\.monthly\b/.test(read('logic')+read('portfolio')+ui));
assert(!/\b(?:b\.missing|h\.gap)\b/.test(read('plan-view')),'Impossible final page branch');
for(const [country,scheme] of [['GB','FSCS'],['CA','CIPF']]){
 for(const id of [country,'RU','BY','DE','RU+BY',country+'+BY'])for(const until of [2,20]){
  const v=profile(country,id,{until,duration:until===2?0:30}),p=build(v,date);
  assert(p.ready,country+'/'+id+' '+p.stop);
  for(const a of p.m.accounts)assert.equal(a.protection.scheme,scheme);
  for(const z of p.m.pieces.filter(z=>z.broker)){
   assert.equal(z.fund.ccy,v.currency);assert(z.url.startsWith('https:'));
   if(z.fund.type==='mutual'){
    assert.equal(country,'GB');assert(z.fund.isin.startsWith('GB')&&z.proof==='fund');
    continue;
   }
   assert.equal(z.fund.venue,country==='GB'?'London Stock Exchange':'Toronto Stock Exchange');
  }
 }
}
for(const [c,expected] of [['LT',['Swedbank','Luminor']],['DE',['Comdirect','ING']]]){
 const p=build(profile(c),date);
 assert.deepEqual(p.today.book.banks.map(b=>b[0]),expected);
 for(const [,url] of p.today.book.banks)if(url)assert(!/google\.com/.test(url));
}

const caseGB=profile('GB','RU',{duration:30});
const gb=build(caseGB,date);
assert.deepEqual(gb.m.pieces.filter(z=>z.broker).map(z=>z.id).sort(),['HLAG','HLAW','HLFT']);
assert.equal(build({...caseGB,net:1015},date).stop,'amount');
assert.equal(build({...caseGB,unavailable:['HL-HLAW']},date).ready,false);
assert.equal(build({...caseGB,citizens:['RU','US']},date).ready,false);
const ca=build(profile('CA','BY',{duration:30}),date);
assert.deepEqual(ca.m.pieces.filter(z=>z.broker).map(z=>z.id).sort(),['VAB','VCN','VXC']);
assert.equal(ca.m.pieces.find(z=>z.id==='VCN').weight,ca.r.stocks*.2);
assert.equal(build(profile('CA','BY',{unavailable:['TD-VXC']}),date).ready,false);
for(const [destination,id] of [['GB','VUKE_X'],['PL','IBCJ']]){
 const p=build(profile('DE','DE',{destination,currency:'EUR',exclusions:['IB','T212']}),date);
 assert(p.m.pieces.some(r=>r.id===id&&r.broker==='ING'));
}

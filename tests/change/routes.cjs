'use strict';
// A search result is not a trade. Count only complete executable plans per profile.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {profile,date,write,codes,units}=require('./support.cjs');
const {build,accessFor,offer,register,markets}=require('../../dist/portfolio');
const {listings}=require('../../dist/catalog'),{accountBook}=require('../../dist/accounts');
const brokers=Object.keys(markets),funds=[...Object.keys(listings),...Object.keys(register.mutual)];
const report={pairs:{},first:{},automatic:{},orders:{},banks:{},coverage:{},profiles:0,ready:0,stops:{}};
const sorted=s=>[...s].sort().join(' ');
function check(v){
 const p=build(v,date);
 if(!p.ready)return p;
 const x=p.today,first=p.m.accounts[0].key;
 assert(!x.reason);
 const witness={residence:v.country,passport:v.citizens.join('+'),spending:v.destination,currency:v.currency,years:v.until,
  only:v.exclusions?.length?first:null,removed:v.unavailable||[]};
 const seen=new Set();
 for(const r of p.m.pieces)if(r.broker){
  const pair=r.broker+'-'+r.id;
  assert(offer(v,x,r.broker,r.id)&&r.url&&r.value+r.add>0,pair);
  const security=r.broker+'-'+(r.fund.isin||r.id);
  assert(!seen.has(security),'Repeated security '+security);seen.add(security);
  report.orders[r.id]??={...witness,broker:r.broker};
 }
 assert(seen.size);
 for(const [name] of x.book.banks)report.banks[x.residence+' '+name]??=witness;
 report.first[first]??=witness;
 if(!v.exclusions&&!v.unavailable)report.automatic[first]??=witness;
 return p;
}
assert.equal(new Set(codes).size,249);
for(const country of codes){
 const eligible=new Set(),etf=new Set(),mf=new Set(),pass=new Set(),used=new Set();
 for(const id of codes){
  const v=profile(country,id,{duration:30,permit:'permanent'}),p=check(v);
  report.profiles++;
  const key=country+'-'+id;
  assert(!report.pairs[key]);
  report.pairs[key]=p.ready?{orders:p.m.pieces.filter(z=>z.broker).map(z=>[z.broker,z.id])}:{stop:p.stop};
  assert(p.ready?report.pairs[key].orders.length:p.stop,key);
  if(!p.ready){report.stops[p.stop]=(report.stops[p.stop]||0)+1;continue}
  report.ready++;pass.add(id);
  for(const a of p.m.accounts)used.add(a.key);
  for(const k of p.today.candidates)for(const f of funds)if(offer(v,p.today,k,f)){
   eligible.add(k);(listings[f]?etf:mf).add(f);
  }
 }
 const blocked=codes.filter(k=>!pass.has(k));
 report.coverage[country]={ready:pass.size,blocked:pass.size?sorted(blocked):'*',eligible:sorted(eligible),used:sorted(used),etf:sorted(etf),mutual:sorted(mf)};
}
// Independent per-broker plans, alternative spending countries and explicit rejected orders.
const regions=['IN','SE','DE','LT','US','AU','NZ','GB','CA','CY','PL','BE','AE','LV','EE','DO','CH'];
for(const c of regions)for(const id of [c,'BY']){
 for(const destination of ['IN','US','GB','FR','IT','PL','CH','DE','CA','LT','ES','AT','AU','GR','NL']){
  for(const until of [20,2])for(const currency of new Set([units[destination],units[c]])){
   const base=profile(c,id,{destination,currency,until,duration:until===2?0:30,permit:'permanent'});
   const x=accessFor(base);
   for(const k of x.candidates){
    const v={...base,exclusions:brokers.filter(b=>b!==k)};
    for(const bond of [false,true]){
     let unavailable=[];
     for(let i=0;i<funds.length;i++){
      const p=check({...v,unavailable});if(!p.ready)break;
      assert.deepEqual(p.m.accounts.map(a=>a.key),[k]);
      const row=p.m.pieces.filter(z=>z.broker&&(z.kind==='bonds')===bond).at(bond?-1:0);
      if(!row)break;
      const pair=k+'-'+row.id;
      assert(!unavailable.includes(pair));unavailable=unavailable.concat(pair);
     }
    }
   }
  }
 }
}
report.missing={instruments:funds.filter(f=>!report.orders[f]),first:brokers.filter(k=>!report.first[k]),
 banks:Object.entries(accountBook.banks).flatMap(([c,list])=>list.map(([name])=>c+' '+name)).filter(k=>!report.banks[k])};
const rows=Object.entries(report.coverage);
const active=rows.filter(([,a])=>a.ready).length;
console.log({active,profiles:report.profiles,ready:report.ready,automatic:Object.keys(report.automatic),stops:report.stops,missing:report.missing});
write('routes',report);
if(process.env.QA_OUT){
 const out=path.join(process.env.QA_OUT,'countries.csv');
 const header='Резидентство;План из 249;Паспорта без плана (* = все);Доступные брокеры;Брокеры в планах;Доступные ETF;Обычные фонды';
 fs.writeFileSync(out,'\ufeff'+[header,...rows.map(([c,a])=>[c,...Object.values(a)].join(';'))].join('\r\n')+'\r\n');
}
assert.equal(report.profiles,62001);
assert.equal(Object.keys(report.pairs).length,report.profiles);
for(const missing of Object.values(report.missing))assert.deepEqual(missing,[]);
const floor=require('../fixtures/coverage-floor.json');
for(const [residents,except,venues] of floor){
 for(const c of residents.split(' ')){
  const a=report.coverage[c];
  assert(a.ready&&a.blocked.split(' ').every(k=>except.split(' ').includes(k)),'Lost passport for '+c);
  for(const k of venues.split(' '))assert(a.eligible.split(' ').includes(k),'Lost broker '+c+' '+k);
 }
}

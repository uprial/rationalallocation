'use strict';
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
const {profile,units,write,date,supported,audit,codes}=require('./support.cjs');
const {build}=require('../../dist/portfolio'),{euStates}=require('../../dist/logic');
const fixture=require('../fixtures/regions.json'),geo={...fixture.europe,...fixture.additional},countries=Object.keys(geo).sort();
assert.equal(countries.length,56);
for(const c of [...euStates,...fixture.postSoviet,'GB','AE'])assert(countries.includes(c),c);
const s={countries:56,pairs:0,profiles:0,full:0,stopped:0,dual:0,cross:0,blocked:0,orders:0};
const csv=[['Резидентство','Гражданство','Лет','Статус','Код остановки','Брокер','Защита','Код','Доля, %','Валюта','Сейчас','В месяц','Источник']];
const cases=[],failures=[];
for(const c of countries){
 assert(codes.includes(c)&&geo[c]===units[c]);
 for(const id of countries){
  s.pairs++;
  for(const [until,duration] of [[4,0],[20,25]]){
   const v=profile(c,id,{until,duration}),p=build(v,date);
   try{audit(v,p,supported(v))}catch(e){failures.push([c,id,'',until===4?'short':'long',c,v.currency].join('/'));continue}
   s.profiles++;cases.push([c,id,until,p.stop||'plan']);
   if(p.stop){s.stopped++;csv.push([c,id,until,'Стоп',p.stop,'','','','',v.currency,'','','']);continue}
   s.full++;
   for(const a of p.m.accounts)for(const z of a.rows){
    csv.push([c,id,until,'План','',a.protection.name,a.protection.scheme,z.fund.ticker,z.weight,v.currency,z.value,z.add,z.url]);s.orders++;
   }
   for(const z of p.m.hold)csv.push([c,id,until,'План','','Банк','','Деньги',z.weight,v.currency,z.value,z.add,'']);
  }
  const cross=profile(id,'RU',{living:c});audit(cross,build(cross,date),c===id&&supported(cross));s.cross++;
  for(const other of ['RU','BY']){
   if(id===other||id==='BY'&&other==='RU')continue;
   const v=profile(c,id+'+'+other),p=build(v,date),q=build({...v,citizens:[other,id]},date);
   audit(v,p,supported(v));assert.equal(q.stop,p.stop);assert.deepEqual(q.m?.accounts,p.m?.accounts);s.dual++;
  }
 }
 const locked=profile(c,'RU',{restricted:true});audit(locked,build(locked,date),false);s.blocked++;
}
if(failures.length){
 const f=process.env.RA_FAILURES||path.join(__dirname,'../fixtures/country-regressions.json');
 const previous=fs.existsSync(f)?JSON.parse(fs.readFileSync(f)):[];
 fs.writeFileSync(f,JSON.stringify([...new Set([...previous,...failures])].sort(),null,1)+'\n');
 throw Error('New missing listings: '+failures.slice(0,8));
}
assert.deepEqual([s.profiles,s.pairs,s.dual,s.cross,s.blocked],[6272,3136,6104,3136,56]);
console.log('Regional',s);write('regions',s);write('regional-status',cases);
if(process.env.QA_OUT)fs.writeFileSync(path.join(process.env.QA_OUT,'regions.csv'),'\ufeff'+csv.map(r=>r.map(x=>'"'+String(x).replaceAll('"','""')+'"').join(';')).join('\r\n'));

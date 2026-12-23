'use strict';
const {base,audit}=require('./support.cjs'),{build}=require('../../dist/portfolio');
let data='';
process.stdin.on('data',chunk=>data+=chunk);
process.stdin.on('end',()=>{
 const rows=m=>m?m.accounts.flatMap(a=>a.rows.map(z=>[a.key,z.id,z.fund.ticker,z.weight,z.value,z.add,a.protection.code,z.url])):[];
 console.log(JSON.stringify(JSON.parse(data).map(item=>{
  const v={...base,...item};
  if(v.exclude_funds){
   const {accessFor}=require('../../dist/portfolio');
   const only=v.country==='US'?'FID':'SWED';
   v.exclusions=accessFor(v).candidates.filter(k=>k!==only);
   v.unavailable=[];
   for(let i=0;i<20;i++){
    const z=build(v).m?.pieces.find(z=>z.broker&&z.fund.type!=='mutual');
    if(!z)break;
    v.unavailable.push(z.broker+'-'+z.id);
   }
  }
  const p=build(v);
  audit(v,p);
  return {stop:p.stop||'',deposits:p.m?.hold.filter(z=>z.deposit).map(z=>z.bank.url)||[],orders:rows(p.m),future:rows(p.future),mix:p.ready?[p.r.stocks,p.r.bonds,p.r.cash]:[]};
 })));
});

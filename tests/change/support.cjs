'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const {build,accessFor,project,register}=require('../../dist/portfolio'),{allocate}=require('../../dist/logic');
const {EU}=require('../fixtures/ru-by.json'),catalog=require('../fixtures/instruments.json');
const read=(k,name)=>vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../../dist/'+k+'.js'),'utf8')+'\n'+name);
const units=read('geography','units'),codes=read('content','regions');
const base={income:0,holding:4,experience:2,bond:2,range:1,flight:1,tip:1,reaction:2,smooth:1,knowledge:2,appetite:1,owned:2,stock25:2,band:2,housing:0,net:3000,expense:1000,capital:95000,until:20,duration:25,draw:1000,permit:'temporary',futurePermit:'temporary'};
const high={reaction:3,bond:3,experience:4,flight:0,tip:0,range:2,smooth:0,knowledge:3,appetite:2,owned:3,stock25:3,band:4};
const low={holding:0,experience:0,reaction:0,bond:0,range:0,flight:4,tip:4,smooth:4,knowledge:0,appetite:0,owned:0,stock25:0,band:0};
const profile=(country,id=country,other={})=>({...base,country,citizens:id.split('+'),destination:country,currency:units[country],...other});
const date=new Date(2026,11,22);
const sum=(list,k)=>list.reduce((s,p)=>s+p[k],0);
const write=(k,v)=>{if(process.env.QA_OUT)fs.writeFileSync(path.join(process.env.QA_OUT,k+'.json'),JSON.stringify(v,null,1))};
const schemes={'C423427':'ICS / ICCL','398/21':'ICF','10109603':'EdW',LB000298:'IID','SEC 8-47257':'SIPC','SEC 8-23292':'SIPC','SEC 8-16514':'SIPC','SEC 8-21570':'SIPC'};
const mutual={SWED:['SWGL','SWEM','SWB'],FID:['FSKAX','FTIHX','FXNAX'],SCH:['SWISX','SWTSX','SFENX','SWAGX']};
function supported(v,c=v.country,permit=v.permit){
 const ids=v.citizens;
 if(v.restricted||ids.some(x=>['IR','SY','CU','KP'].includes(x)))return false;
 if(c!=='US'&&(v.us||ids.includes('US')))return false;
 if(c in EU){
  if(ids.some(x=>['BY','RU'].includes(x))&&!ids.some(x=>x in EU)&&!['permanent','temporary'].includes(permit)&&
    (ids.includes('BY')||!ids.some(x=>['NO','LI','CH','IS'].includes(x))))return false;
  return !(c==='BE'&&ids.includes('BY'));
 }
 if(['NO','IS','LI'].includes(c))return !ids.some(x=>x==='RU'||x==='BY');
 return ['US','AE','AU','QA','CH'].includes(c);
}
function audit(v,p,expected=undefined){
 if(expected!==undefined)assert.equal(p.ready,expected,JSON.stringify([v.country,v.citizens,v.permit,v.until,v.destination,v.currency,p.stop]));
 if(!p.ready){assert(p.stop&&!p.m&&!p.future);return}
 assert(!p.stop&&p.m);
 const {b,h,r}=p;
 assert.equal(b.total,b.paid+b.reserve+h.allocated+h.liquid);
 const exact=allocate(v);
 for(const m of [p.m,p.future].filter(Boolean)){
  const c=m.access.residence;
  assert(m.accounts.length>0&&m.pieces.length&&!m.access.reason);
  const weights=['stocks','bonds','cash'].map((k,i)=>{
   const w=sum(m.pieces.filter(z=>i===0?['world','local'].includes(z.kind):z.kind===k),'weight');
   assert.equal(w,(r.vanguard[i]+r.schwab[i])/2);assert.equal(w,exact[k]);return w;
  });
  assert.equal(sum(m.pieces,'weight'),100);
  assert.equal(sum(m.pieces,'value'),m.amount);
  assert.equal(sum(m.pieces,'add'),m.add);
  assert(m.hold.every(z=>z.kind==='cash'&&!z.broker));
  for(const z of m.blocks){
   const parts=m.pieces.filter(row=>row.id===z.id&&row.kind===z.kind);
   for(const k of ['value','add','weight'])assert.equal(sum(parts,k),z[k]);
  }
  for(const a of m.accounts){
   const key=a.key,t=a.protection;
   assert(!v.exclusions?.includes(key));
   assert(t.name&&t.registry?.startsWith('https://')&&schemes[t.code]&&schemes[t.code]===t.scheme);
   if(v.citizens.includes('BY'))assert.notEqual(key,'IB');
   if(['FID','SCH','VBS'].includes(key))assert.equal(c,'US');
   if(key==='VBS')assert(v.citizens.includes('US'));
   if(key==='EXP')assert(['AE','AU','CH','QA'].includes(c));
   if(key==='SWED')assert.equal(c,'LT');
   if(key==='T212')assert(c in EU||['IS','NO','LI'].includes(c));
   if(key==='IB')assert(c in EU||['US','LI','NO','IS'].includes(c));
   assert.equal(sum(a.rows,'weight'),a.weight);
   assert.equal(new Set(a.rows.map(z=>z.id)).size,a.rows.length,'R47 duplicate order at '+key);
   for(const z of a.rows){
    assert.equal(z.broker,key);assert(z.weight>0&&z.fund?.ticker&&z.url?.startsWith('https://')&&!v.unavailable?.includes(key+'-'+z.id));
    assert(z.value||z.add);
    if(z.fund.type==='mutual'){
     assert(mutual[key]?.includes(z.id)&&z.proof==='fund'&&z.fund.identifier&&!z.fund.venue);
    }else{
     assert(!v.noETF);assert.equal(z.fund.venue,catalog[z.id].venue);assert.equal(catalog[z.id].id.length===9?z.fund.isin.slice(2,-1):z.fund.isin,catalog[z.id].id);
     assert(['contract','card','vanguard','listed'].includes(z.proof));if(z.proof==='listed')assert(z.terms?.startsWith('https://'));
     if(z.proof==='card')assert(catalog[z.id].catalogue);
     if(z.proof==='contract')assert(z.contractId);
    }
   }
  }
  assert.equal(m.accounts.flatMap(a=>a.rows).length,m.pieces.length-m.hold.length);
 }
}
module.exports={base,high,low,units,codes,profile,date,sum,write,audit,supported,read};

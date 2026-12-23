'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const {allocate}=require('../../dist/logic');
const {EU}=require('../fixtures/regions.json'),catalog=require('../fixtures/instruments.json');
const read=(k,name)=>vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../../dist/'+k+'.js'),'utf8')+'\n'+name);
const units=read('geography','units'),codes=read('geography','regions');
const {base,high,low}=require('../fixtures/profiles.json');
const profile=(country,id=country,other={})=>({...base,country,citizens:id.split('+'),destination:country,currency:units[country],...other});
const legacyProfile=(country,id=country,patch={})=>profile(country,id,{tolerance:4,...patch});
const household=(patch={})=>legacyProfile('DE','DE',{capital:230000,expense:2000,net:4300,
 existing:0,houseCountry:'DE',price:320000,down:20,cost:6.5,rate:5,term:25,duration:26,draw:2000,...patch});
const date=new Date(2026,11,22);
const sum=(list,k)=>list.reduce((s,p)=>s+p[k],0);
const write=(k,v)=>{if(process.env.QA_OUT)fs.writeFileSync(path.join(process.env.QA_OUT,k+'.json'),JSON.stringify(v,null,1))};
// Hooks run a temporary checkout. Persist only the failed combinations in the working history.
function remember(keys){
 const file=process.env.RA_FAILURES||path.join(__dirname,'../fixtures/country-regressions.json');
 const previous=fs.existsSync(file)?JSON.parse(fs.readFileSync(file)):[];
 const merged=[...new Set([...previous,...keys])].sort();
 fs.writeFileSync(file,JSON.stringify(merged,null,1)+'\n');
}
const international=Object.assign({},...Object.values(require('../fixtures/international.json')));
const worldwide=require('../fixtures/access-world.json');
const ibAbroad=[...worldwide.ibLLC,...worldwide.ibIndia,...worldwide.ibPrincipal,...worldwide.ibDubai];
const region212=require('../fixtures/t212-regions.json');
const ukInvest=region212.codes.slice(0,region212.entities[0].length);
const overseasFR=region212.codes.slice(-5);
function retail212(c,ids){
 if(!ukInvest.includes(c)&&c!=='CH')return false;
 if(ids.some(x=>x in EU))return true;
 if(ids.includes('BY'))return false;
 return !ids.includes('RU')||ids.some(x=>['CH','NO','IS','LI'].includes(x));
}
const schemes={'KNF · KRS 0000217580':'KDPW','SEC 8-70745':'SIPC','FCA 801128':'FSCS','SEC 8-70646':'SIPC','FCA 609146':'FSCS','EdB 1137':'EdB','FCA 115248':'FSCS','CIRO · TD Direct Investing':'CIPF','4.1-1/31':'Tagatisfond','SEC 8-69161':'SIPC','C423427':'ICS / ICCL','398/21':'ICF','10109603':'EdW',LB000298:'IID','SEC 8-47257':'SIPC','SEC 8-23292':'SIPC','SEC 8-16514':'SIPC','SEC 8-21570':'SIPC'};
const mutual={HL:['HLAW','HLFT','HLST','HLAG'],SWED:['SWGL','SWEM','SWB'],FID:['FSKAX','FTIHX','FXNAX'],SCH:['SWISX','SWTSX','SFENX','SWAGX']};
function supported(v,c=v.country,permit=v.permit){
 const ids=v.citizens;
 if(v.restricted||ids.some(x=>['IR','SY','CU','KP'].includes(x)))return false;
 if(c!=='US'&&(v.us||ids.includes('US')))return ids.includes('US')&&c in international;
 if(c in EU||overseasFR.includes(c)){
  if(ids.some(x=>['BY','RU'].includes(x))&&!ids.some(x=>x in EU)&&!['permanent','temporary'].includes(permit)&&
    (ids.includes('BY')||!ids.some(x=>['NO','LI','CH','IS'].includes(x))))return false;
  return true;
 }
 if(['NO','IS','LI'].includes(c)){
  if(ids.some(x=>x in EU))return true;
  if(ids.includes('BY'))return false;
  return !ids.includes('RU')||ids.some(x=>['CH','NO','IS','LI'].includes(x))||['permanent','temporary'].includes(permit);
 }
 if(retail212(c,ids))return true;
 if(worldwide.hapi.includes(c)&&!ids.some(k=>['RU','BY'].includes(k)))return true;
 return c==='US'||c==='GB'||c==='CA'||c==='NZ'||c in international||ibAbroad.includes(c)&&!ids.includes('BY');
}
function audit(v,p,expected=undefined){
 if(expected!==undefined)assert.equal(p.ready,expected,JSON.stringify([v.country,v.citizens,v.permit,v.until,v.destination,v.currency,p.stop]));
 if(!p.ready){assert(p.stop&&!p.m&&!p.future);return}
 assert(!p.stop&&p.m);
 const {b,h,r}=p;
 assert.equal(b.total,b.reserve+h.allocated+h.liquid);
 for(const m of [p.m,p.future].filter(Boolean)){
  const exact=allocate(m===p.m?v:{...v,until:Math.max(0,v.until-Math.floor(p.move/12))});
  const risk=m===p.m?r:exact;
  const c=m.access.residence;
  assert((m.accounts.length>0||m.pieces.some(z=>z.deposit&&z.bank.country===c))&&m.pieces.length&&!m.access.reason);
  const weights=['stocks','bonds','cash'].map((k,i)=>{
   const w=sum(m.pieces.filter(z=>i===0?['world','local'].includes(z.kind):z.kind===k),'weight');
   assert.equal(w,(risk.vanguard[i]+risk.schwab[i])/2);assert.equal(w,exact[k]);return w;
  });
  assert.equal(sum(m.pieces,'weight'),100);
  assert.equal(sum(m.pieces,'value'),m.amount);
  assert.equal(sum(m.pieces,'add'),m.add);
  assert(m.hold.every(z=>(z.kind==='cash'||z.deposit&&z.bank.currency===v.currency)&&!z.broker));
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
   if(key==='HL')assert.equal(c,'GB');
   if(key==='TD')assert.equal(c,'CA');
   if(key==='ING')assert.equal(c,'DE');
   if(key==='LY')assert(['BE','LT'].includes(c));
   if(key==='EXP')assert(c in international);
   if(key==='HAPI')assert(worldwide.hapi.includes(c)&&!v.us&&!v.citizens.some(k=>['RU','BY','US'].includes(k)));
   if(key==='STK')assert(c==='NZ'||c==='AU');
   if(key==='SWED')assert.equal(c,'LT');
   if(key==='T212'){
    assert(c in EU||['IS','NO','LI'].includes(c)||overseasFR.includes(c)||retail212(c,v.citizens));
    assert(!v.us&&!v.citizens.includes('US'));
    if(ukInvest.includes(c))assert.equal(t.code,'FCA 609146');
   }
   if(key==='IB')assert(c in EU||['US','LI','NO','IS'].includes(c)||ibAbroad.includes(c));
   assert.equal(sum(a.rows,'weight'),a.weight);
   assert.equal(new Set(a.rows.map(z=>z.id)).size,a.rows.length,'R47 duplicate order at '+key);
   for(const z of a.rows){
    assert.equal(z.broker,key);assert(z.weight>0&&z.fund?.ticker&&z.url?.startsWith('https://')&&!v.unavailable?.includes(key+'-'+z.id));
    assert(z.value||z.add);
    if(z.fund.type==='mutual'){
     assert(mutual[key]?.includes(z.id)&&z.proof==='fund'&&z.fund.identifier&&!z.fund.venue);
    }else{
     assert.equal(z.fund.venue,catalog[z.id].venue);assert.equal(catalog[z.id].id.length===9?z.fund.isin.slice(2,-1):z.fund.isin,catalog[z.id].id);
     assert(['contract','card','vanguard','listed'].includes(z.proof));if(z.proof==='listed')assert(z.terms?.startsWith('https://'));
     if(z.proof==='card')assert(catalog[z.id].catalogue);
     if(z.proof==='contract')assert(z.contractId);
    }
   }
  }
  assert.equal(m.accounts.flatMap(a=>a.rows).length,m.pieces.length-m.hold.length);
 }
}
// Exclude concrete broker–listing pairs, the same IDs as the result controls.
const allEtfs=Object.keys(catalog);
const unavailableEtfs=Object.keys(require('../../dist/portfolio').markets).flatMap(k=>allEtfs.map(id=>k+'-'+id));
module.exports={unavailableEtfs,legacyProfile,household,remember,base,high,low,units,codes,profile,date,sum,write,audit,supported,read};

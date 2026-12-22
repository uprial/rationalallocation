'use strict';
// Liquid unlevered portfolio. Reference weights transcribed from the slides, independent
// of the application catalogue, risk tables and router. Amounts are read from orders.
const assert=require('node:assert/strict'),fs=require('node:fs');
const {build}=require('../../dist/portfolio.js');
const isin={all:'IE00BK5BQT80',eur:'IE00BDBRDM35',dax:'DE0005933931',vt:'US9220427424',
 ru:'RU000A0ZZH92',gov:'RU000A1000F9',corp:'RU000A100P44',us:'US9229087690',ex:'US9219097683',bnd:'US9219378356',
 sp:'IE00BFMXXD54',dev:'IE0006WW1TQ4',em:'IE00BKM4GZ66',globalUSD:'IE00BZ043R46',
 ca:'CA92205P1045',exCA:'CA92206Q1019',cad:'CA46430T1093',au:'AU00000A2000',developed:'AU0000269995',vge:'AU000000VGE8',aud:'AU0000202756'};
const ref={836:{all:95,eur:5},838:{vt:100},840:{all:64,dax:16,eur:20},843:{all:30,ru:30,gov:33.2,corp:6.8},846:{us:55,ex:20,bnd:25}};
const distance=(a,b)=>[...new Set([...Object.keys(a),...Object.keys(b)])].reduce((s,k)=>s+Math.abs((a[k]||0)-(b[k]||0)),0)/2;
assert.equal(distance({all:64,dax:16,eur:20},{all:80,eur:20}),16);
const profile={...require('./support.cjs').base,country:'LT',destination:'LT',income:0,net:3000,expense:1000,capital:24000,until:25,duration:30,draw:1000,
 tolerance:5,reaction:3,experience:2,bond:2,housing:0,currency:'EUR'};
const seen=[],errors=[];

const {audit,supported}=require('./support.cjs');
function check(label,slide,v,expected=ref[slide],raw=ref[slide]){
 const x={...profile,...v},name=[label,x.country,x.citizens.join('+'),x.capital,x.until].join('/');
 const p=build(x);audit(x,p,supported(x));
 if(p.stop){seen.push({name,slide,stop:p.stop});return}
 const {m,r}=p;
 const w=Object.fromEntries(m.blocks.filter(z=>z.fund).map(z=>[Object.keys(isin).find(k=>isin[k]===z.fund.isin)||z.id,z.weight]));
 const de=slide===840&&!x.housing;
 if(slide===846){
  assert(Math.abs(w.sp/r.stocks-.73)<.02);
  assert(Math.abs(w.dev/r.stocks-.19)<.02);
  assert(Math.abs(w.em/r.stocks-.08)<.02);
  assert.equal(w.globalUSD,r.bonds);
 }else{
  assert.equal(w[x.country==='AU'?'vt':'all'],r.stocks-(de?Math.round(.4*r.stocks)/2:0));
  if(de)assert.equal(w.dax,Math.round(.4*r.stocks)/2);else assert(!w.dax);
  if(r.bonds)assert.equal(w[x.country==='AU'?'bnd':'eur'],r.bonds);
 }
 const gap=distance({...w,cash:r.cash},raw);
 seen.push({name,slide,via:true,gap,w,cash:r.cash});
}
const ids=['LT','DE','RU','LT+RU','UA','BR','IN','BY','KZ','CN'];
for(const p of ids)for(const [capital,net] of [[3000,3000],[24000,3000],[60000,1000],[151113,3567],[900023,3101]])for(const until of [20,25,30]){
 const v={citizens:p.split('+'),capital,net,until};
 check('LT',836,v);
 const germany={...v,country:'DE',destination:'DE',reaction:2};
 check('DE',840,germany);
 check('DE-loss40',840,{...germany,tolerance:4},{all:60,dax:15,eur:25},ref[840],5);
 check('DE-10years',840,{...germany,until:10,duration:until},{all:48,dax:12,eur:40},ref[840],20);
 const home={...germany,housing:1};
 check('DE-no-tilt',840,home,{all:80,eur:20},ref[840],16);
}
// Comparable profiles across the entire UCITS subset of EU + Five Eyes.
// The spending market is fixed even where the country of residence changes.
for(const country of 'AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE GB'.split(' ')){
 for(const p of ['RU',country,'RU+'+country,'RU+BY','IN','UA','BR','KZ']){
  const v={country,citizens:p.split('+'),currency:'EUR',capital:112147,net:3347};
  check('LT-expenses',836,v);
  check('DE-expenses',840,{...v,destination:'DE',reaction:2});
 }
}
for(const p of ['CH','US','CH+RU','US+RU'])for(const until of [25,31])for(const capital of [12000,60000,150001])
 check('BY-reference',838,{country:'BY',citizens:p.split('+'),destination:'MULTI',currency:'USD',capital,until},ref[838],ref[838],0,false);
for(const citizens of [['RU'],['RU','KZ'],['AM']])for(const capital of [6000000,8050321,30000000])for(const until of [10,15,20])
 check('RU-reference',843,{country:'RU',destination:'RU',currency:'RUB',citizens,capital,expense:100000,net:140000,reaction:2,tolerance:4,until},{ru:30,all:30,gov:33,corp:7},ref[843],.2,false);
for(const p of ['LT','RU','LT+RU','BY','DE','US','RU+US'])for(const capital of [372000,420000,540000,712519])for(const duration of [30,45,60]){
 const v={citizens:p.split('+'),income:3,housing:1,capital,until:0,duration,net:0,currency:'USD',destination:'MULTI',tolerance:4,reaction:2};
 if(p.includes('US'))check('FI-US',846,v);
 else{
  // Regional equity and defensive weights only. An aggregate global bond fund
  // with USD hedging does not replicate US-only bonds or deposits.
  const proxy={sp:55,dev:14,em:6,globalUSD:25};
  check('FI-UCITS',846,v,proxy,proxy);
 }
}
// Adaptations for ex-domestic index funds. Preserve the domestic market at neutral
// weight even with a home, and keep EM in the global sleeve, rounded to whole points.
for(const p of ['RU','RU+DE','BR','BY','IN','AU','CA'])for(const housing of [0,1])for(const capital of [3000,95321,341110]){
 const v={citizens:p.split('+'),housing,capital};
 const au=housing?{developed:84,vge:10,au:1,aud:5}:{developed:68,vge:8,au:19,aud:5};
 const ca=housing?{exCA:92,ca:3,cad:5}:{exCA:76,ca:19,cad:5};
 check('AU-global',836,{...v,country:'AU',destination:'AU',currency:'AUD'},au,au);
 check('CA-global',836,{...v,country:'CA',destination:'CA',currency:'CAD'},ca,ca);
}

const summary={count:seen.length,orderCases:seen.filter(x=>x.via).length,byTest:{}};
assert.equal(summary.count,1417);
for(const x of seen){
 const k=x.name.split('/')[0],r=summary.byTest[k]??={n:0,slide:x.slide,maxGap:0,blocked:0};
 r.n++;if(x.stop)r.blocked++;else r.maxGap=Math.max(r.maxGap,x.gap);
}
console.log('Rial',summary.count,summary.orderCases);
require('./support.cjs').write('rial',{summary,seen});

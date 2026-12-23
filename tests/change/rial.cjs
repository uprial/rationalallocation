'use strict';
// Liquid unlevered portfolio. Reference weights transcribed from the slides, independent
// of the application catalogue, risk tables and router. Amounts are read from orders.
const assert=require('node:assert/strict');
const {build}=require('./plans.cjs');
const examples=require('../../data/rial/model-portfolios.json');
const {EU}=require('../fixtures/regions.json');
const isin={all:'IE00BK5BQT80',eur:'IE00BDBRDM35',dax:'DE0005933931',vt:'US9220427424',
 ru:'RU000A0ZZH92',gov:'RU000A1000F9',corp:'RU000A100P44',us:'US9229087690',ex:'US9219097683',bnd:'US9219378356',
 sp:'IE00BFMXXD54',dev:'IE0006WW1TQ4',em:'IE00BKM4GZ66',globalUSD:'IE00BZ043R46'};
const alias=Object.fromEntries(Object.entries(isin).map(([key,id])=>[id,key]));
const ref={},goals={};
for(const {slide,goal,percentByISIN} of examples){
 goals[slide]=goal;
 ref[slide]=Object.fromEntries(Object.entries(percentByISIN).map(([id,w])=>{
  assert(alias[id],id);return [alias[id],w];
 }));
}
const distance=(a,b)=>[...new Set([...Object.keys(a),...Object.keys(b)])].reduce((s,k)=>s+Math.abs((a[k]||0)-(b[k]||0)),0)/2;
assert.equal(distance(ref[840],{all:80,eur:20}),16);
const {audit,supported,write,base}=require('./support.cjs');
const profile={...base,country:'LT',destination:'LT',capital:24000,until:25,duration:30,tolerance:5,reaction:3,currency:'EUR'};
const seen=[];
// Upper bounds in percentage points on these fixed profiles, never adjustments to the planner.
const limits={LT:15,DE:2.5,'DE-loss40':2.5,'DE-10years':5,'DE-no-tilt':18.5,
 'LT-expenses':15,'DE-expenses':2.5,'FI-UCITS':20,'AU-global':15};

function check(label,slide,v){
 const x={...profile,...v},name=[label,x.country,x.citizens.join('+'),x.capital,x.until,x.duration,x.housing].join('/');
 const p=build(x);audit(x,p,supported(x));
 if(p.stop){
  assert.equal(p.stop,x.citizens.includes('US')?'us':'country',name);
  seen.push({name,slide,stop:p.stop});return
 }
 const {m,r}=p;
 const w={};
 for(const z of m.blocks.filter(z=>z.fund)){
  const key=alias[z.fund.isin]||z.id;
  w[key]=(w[key]||0)+z.weight;
 }
 const raw={...w};
 for(const b of m.blocks.filter(z=>z.anchor)){
  const global=slide===846?'globalUSD':x.country==='GB'?'AGBP':x.country==='BE'&&x.citizens.includes('BY')?'VAGF':'eur';
  assert(['IS0P','IS0L','IS0M','IFRB','X03G','EUNH','IGLT','CBU7','IBCA','IBGS_AS','IBGS','IGLS','IB01'].includes(b.id));
  if(w[global])assert(Math.abs(w[global]-b.weight)<=.5);
  w[global]=(w[global]||0)+b.weight;delete w[b.id];
 }
 const de=slide===840&&!x.housing;
 // The historical sleeve was 16% of liquid assets. Measure the newly
 // authorised shift independently and retain the original absolute ISIN gap.
 const liquid=x.capital-3000||x.net-x.expense;
 const newTilt=de?Math.min(r.stocks,liquid>0?Math.round(40*(liquid+3000)/liquid)/2:0):0;
 const belgianSubstitute=x.country==='BE'&&x.citizens.includes('BY');
 if(belgianSubstitute&&r.bonds){
  assert.equal(w.VAGF,r.bonds);
  assert(m.blocks.some(z=>z.id==='VAGF'&&z.fund.isin==='IE00BG47KH54'&&z.fund.ccy==='EUR'));
 }
 if(x.country==='GB'){
  assert.equal((w.all||w.HLAW),r.stocks);
  assert.equal((w.AGBP||w.HLAG),r.bonds);
 }else if(x.country==='CA'){
  assert.equal((w.VXC||0)+(w.VCN||0),r.stocks);
  assert.equal(w.VAB,r.bonds);
 }else if(slide===846){
  assert(Math.abs(w.sp/r.stocks-.73)<.02);
  assert(Math.abs(w.dev/r.stocks-.19)<.02);
  assert(Math.abs(w.em/r.stocks-.08)<.02);
  assert.equal(w.globalUSD,r.bonds);
 }else{
  assert.equal(w[x.country==='AU'?'vt':'all'],r.stocks-(de?newTilt:0));
  if(de)assert.equal(w.dax,newTilt);else assert(!w.dax);
  if(r.bonds)assert.equal(w[x.country==='AU'?'bnd':belgianSubstitute?'VAGF':'eur'],r.bonds);
 }
 // Keep the literal instrument difference even where only asset classes are comparable.
 const isinGap=distance({...raw,cash:r.cash},ref[slide]);
 const grouped=['GB','CA'].includes(x.country)?{all:x.country==='GB'?w.all||w.HLAW:w.VXC+w.VCN,eur:w.AGBP||w.HLAG||w.VAB}:slide===846?{us:w.sp,ex:w.dev+w.em,bnd:w.globalUSD}
  :x.country==='AU'?{all:w.vt,eur:w.bnd}:belgianSubstitute?{...w,VAGF:0,eur:w.VAGF||0}:w;
 const gap=distance({...grouped,cash:r.cash},ref[slide]);
 const agreedShift=de&&x.country!=='GB'?Math.abs(newTilt-Math.round(.4*r.stocks)/2):0;
 assert(gap<=agreedShift+(x.country==='GB'&&de?limits['DE-no-tilt']:x.country==='CA'?limits['AU-global']:limits[label]),name+' '+gap);
 seen.push({name,slide,via:true,gap,isinGap,w:raw,cash:r.cash});
}
const ids=['LT','DE','RU','LT+RU','UA','BR','IN','BY','KZ','CN'];
for(const p of ids)for(const [capital,net] of [[3000,3000],[24000,3000],[60000,1000],[151113,3567],[900023,3101]])for(const until of [20,25,30]){
 const v={citizens:p.split('+'),capital,net,until};
 check('LT',836,v);
 const germany={...v,country:'DE',destination:'DE',reaction:2};
 check('DE',840,germany);
 check('DE-loss40',840,{...germany,tolerance:4});
 check('DE-10years',840,{...germany,until:10,duration:until});
 const home={...germany,housing:1};
 check('DE-no-tilt',840,home);
}
// Comparable profiles across the entire UCITS subset of EU + Five Eyes.
// The spending market is fixed even where the country of residence changes.
for(const country of [...Object.keys(EU),'GB']){
 for(const p of ['RU',country,'RU+'+country,'RU+BY','IN','UA','BR','KZ']){
  const v={country,citizens:p.split('+'),currency:'EUR',capital:112147,net:3347};
  check('LT-expenses',836,v);
  check('DE-expenses',840,{...v,destination:'DE',reaction:2});
 }
}
for(const p of ['CH','US','CH+RU','US+RU'])for(const until of [25,31])for(const capital of [12000,60000,150001])
 check('BY-reference',838,{country:'BY',citizens:p.split('+'),destination:'MULTI',currency:'USD',capital,until});
for(const citizens of [['RU'],['RU','KZ'],['AM']])for(const capital of [6000000,8050321,30000000])for(const until of [10,15,20])
 check('RU-reference',843,{country:'RU',destination:'RU',currency:'RUB',citizens,capital,expense:100000,net:140000,reaction:2,tolerance:4,until});
for(const p of ['LT','RU','LT+RU','BY','DE','US','RU+US'])for(const capital of [372000,420000,540000,712519])for(const duration of [30,45,60]){
 const v={citizens:p.split('+'),income:3,housing:1,capital,until:0,duration,net:0,currency:'USD',destination:'MULTI',tolerance:4,reaction:2};
 check(p.includes('US')?'FI-US':'FI-UCITS',846,v);
}
// Overseas availability and use of alternative securities, with and without a home.
for(const p of ['RU','RU+DE','BR','BY','IN','AU','CA'])for(const housing of [0,1])for(const capital of [3000,95321,341110]){
 const v={citizens:p.split('+'),housing,capital};
 check('AU-global',836,{...v,country:'AU',destination:'AU',currency:'AUD'});
 check('CA-global',836,{...v,country:'CA',destination:'CA',currency:'CAD'});
}

const summary={count:seen.length,orderCases:seen.filter(x=>x.via).length,byTest:{}};
assert.equal(summary.count,1417);
// 16 new UK cases, 42 Canadian cases. All seven Canadian passport profiles have a route.
assert.equal(summary.orderCases,1284+16+42);
for(const x of seen){
 const k=x.name.split('/')[0],r=summary.byTest[k]??={n:0,slide:x.slide,goal:goals[x.slide],maxGap:null,maxIsinGap:null,blocked:0};
 r.n++;
 if(x.stop)r.blocked++;
 else{
  r.maxGap=Math.max(r.maxGap??0,x.gap);
  r.maxIsinGap=Math.max(r.maxIsinGap??0,x.isinGap);
 }
}
// R66. Distinguish horizons and owned homes. An unavailable plan has no measurable distance.
assert.equal(new Set(seen.map(x=>x.name)).size,seen.length,'R66 duplicate scenario names');
for(const row of Object.values(summary.byTest)){
 if(row.n===row.blocked)assert.equal(row.maxGap,null,'R66 no portfolio to compare');
}
console.log('Rial',summary.count,summary.orderCases);
write('rial',{summary,seen});

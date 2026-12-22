'use strict';
// Regression cases from the independent broker and cash-flow audit.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const {build,project,markets}=require('../../dist/portfolio');
const {euStates}=require('../../dist/logic');
const {listings,refs}=require('../../dist/catalog');
const read=f=>fs.readFileSync(path.join(__dirname,'../../dist/'+f+'.js'),'utf8');
const profile={...require('./support.cjs').base,country:'CY',citizens:['BY'],permit:'temporary',destination:'CY',currency:'EUR',income:0,net:2500,expense:1000,capital:95000,until:20,duration:25,draw:1000,tolerance:4,reaction:2,experience:2,bond:2,housing:0};
const calc=(extra={})=>build({...profile,...extra},new Date(2026,11,22));
const results=[];
function test(id,label,fn){
 try{const cases=fn();results.push({id,label,cases});console.log(id,label,cases)}
 catch(e){results.push({id,label,error:e.message.slice(0,200)});console.error(id,label,e.message.slice(0,180))}
}
test('R18','Британское сокращение UK не выбирает Украину',()=>{
 const score=vm.runInNewContext(read('country')+'\ncountryScore');
 const regions=vm.runInNewContext(read('content')+'\nregions');
 let n=0;
 for(const lang of ['en','ru']){
  const names=new Intl.DisplayNames(lang,{type:'region'});
  const opts=Array.from(regions,value=>({value,label:names.of(value)})).sort((a,b)=>a.label.localeCompare(b.label,lang));
  for(const [text,code] of [['UK','GB'],[' uk ','GB'],['GB','GB'],['UA','UA'],['UKR','UA'],['Ukraine','UA'],['Украина','UA'],['UKRA','UA']]){
   const rank=opts.map(x=>[x.value,score(x,text)]).filter(x=>x[1]>=0).sort((a,b)=>a[1]-b[1]);
   assert.equal(rank[0]?.[0],code,lang+' '+text);
   if(text.trim().toLowerCase()==='uk')assert.equal(rank[0][1],0,'blur must commit UK too');
   n++;
  }
 }
 return n;
});

test('R19','Нулевой старт не создаёт мнимых покупок или комиссий',()=>{
 const p=calc({capital:3000});
 assert(p.m.pieces.every(z=>z.value===0&&z.add>0));
 assert.equal(p.m.add,1500);assert.equal(p.m.amount,0);return p.m.pieces.length;
});
test('R20','Продажа паёв и депозитарий при втором паспорте ЕЭЗ или Швейцарии',()=>{
 let n=0;
 for(const country of euStates)for(const passport of ['CH','IS','LI','NO'])for(const order of [false,true]){
  const pair=c=>order?[passport,c]:[c,passport];
  const v={...profile,country,destination:country,citizens:pair('RU'),permit:'none'};
  const p=build(v);

  assert.equal(p.m.access.docs,'eea');assert(project(v,p).initial[3]<100);
  for(const citizens of [pair('BY'),[...pair('RU'),'BY']]){
   const w={...v,citizens};assert.equal(build(w).stop,'permit');
   const p=calc({...w,permit:'temporary'});
   assert(p.ready&&!p.m.access.candidates.includes('IB'));
   if(country==='BE')assert.deepEqual(p.m.access.candidates,['LY']);
  }
  assert(!calc({...v,restricted:true}).m);n++;
 }
 return n;
});
test('R21','Два дополнительных листинга с прямыми карточками, исключения SGOV сохранены',()=>{
 for(const [id,code] of [['IBGS_AS','IBGS.NL'],['CHSPI','CHSPI.CH']]){
  assert.equal(refs[listings[id].proof],'https://www.trading212.com/trading-instruments/invest/'+code);
 }
 assert(!listings.SGOV.proof);
 return 3;
});
test('R22','Евро на короткий срок без лишней конвертации через GBP',()=>{
 const only=Object.keys(markets).filter(k=>k!=='T212');
 let n=0;
 for(const country of ['PL','CY','LT'])for(const citizen of ['BY','RU']){
  const v={country,citizens:[citizen],until:4,duration:0,exclusions:only};
  const b=calc(v).m.pieces.find(x=>x.kind==='bonds');
  assert.equal(b.id,'IBGS_AS');assert.equal(b.fund.ccy,'EUR');
  assert.equal(b.broker,'T212');assert.equal(b.proof,'card');
  const alt=calc({...v,unavailable:['T212-IBGS_AS']}).m.pieces.find(x=>x.kind==='bonds');
  assert.equal(alt.id,'IBGS');assert.equal(alt.fund.isin,b.fund.isin);
  assert.equal(alt.broker,'T212');assert.equal(alt.value,b.value);assert.equal(alt.add,b.add);

  const none=calc({...v,unavailable:['T212-IBGS','T212-IBGS_AS']});
  assert.equal(none.stop,'bonds');n++;
 }
 return n;
});
test('R23','Отклонённый швейцарский ETF не заменяется фондом без допуска UCITS',()=>{
 const v={destination:'CH',currency:'CHF',unavailable:['T212-XSMI']};
 const p=calc(v);assert.equal(p.m.world,p.r.stocks);
 assert(!p.m.pieces.some(r=>r.id==='CHSPI'));return 1;
});
test('R24','Одинаковые тикеры различаются по площадке',()=>{
 for(const [a,b] of [['VWCE','VWCE_AS'],['IBGS','IBGS_AS']]){
  assert.equal(listings[a].isin,listings[b].isin);assert.notEqual(listings[a].venue,listings[b].venue);
 }
 return 2;
});
console.log('R18–24',results.length);
assert.equal(results.length,7);assert(!results.some(x=>x.error),JSON.stringify(results));

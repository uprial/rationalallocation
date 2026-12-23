'use strict';
// Admissions are explicit. An unsupported route is different from a personal rejection.
const assert=require('node:assert/strict');
const {profile,date,write,audit}=require('./support.cjs');
const {accessFor,build,gate,register,offer,project,markets}=require('../../dist/portfolio');
const routes=require('../fixtures/access-world.json');
const stats={accounts:0,products:0,stops:0};
const only=key=>Object.keys(markets).filter(k=>k!==key);
const flights=['VT','BND','SGOV','VTI','VXUS','EWG','EWU'];
function usETF(c,who,key,code,proof){
 const v=profile(c,who,{exclusions:only(key),duration:45,permit:'permanent'});
 const x=accessFor(v);
 assert.deepEqual(x.candidates,[key],[c,who,key,x.reason].join('/'));
 for(const id of flights){
  const z=offer(v,x,key,id);
  assert(z&&z.proof===proof&&z.fund.ccy==='USD'&&z.fund.isin.startsWith('US'),[c,who,key,id]);
  assert(['NYSE Arca','Nasdaq','NYSE'].includes(z.fund.venue));
  if(key==='IB')assert(z.url.includes(z.contractId));
  stats.products++;
 }
 for(const id of ['VWCE','IB01','SWB','VAB','FXNAX'])assert.equal(offer(v,x,key,id),null);
 for(const until of [20,4]){
  const w={...v,until,duration:until===4?0:45};
  const p=build(w,date);audit(w,p,true);
  const a=p.m.accounts[0];
  assert.equal(p.m.accounts.length,1);
  assert.equal(a.protection.code,code);assert.equal(a.protection.scheme,'SIPC');
  assert.deepEqual(a.rows.map(z=>z.id).sort(),[until===4?'SGOV':'BND','VT'],c+'/'+who);
  const alt=build({...w,unavailable:[key+'-VT']},date);
  assert(alt.ready);
  assert.deepEqual(alt.m.accounts[0].rows.map(z=>z.id).sort(),[until===4?'SGOV':'BND','VTI','VXUS'].sort());
  stats.accounts++;
 }
 for(const deny of [{restricted:true},{citizens:['KP',who]},{unavailable:flights.map(id=>key+'-'+id)}]){
  assert(gate({...v,...deny},1));stats.stops++;
 }
}
// R98. A supported IBKR LLC cash account must get US listings, even after a move.
// Do not propagate this route to another member of the group, or over the IR veto.
// R100. Newly usable countries must keep the owner's linked reserve accounts
// in the public build as well as in the full research inventory.
assert.equal(build(profile('KG','KG'),date).today.book.banks[0][1],'https://bakai.kg/en/open-account/');
for(const [country,bank] of Object.entries({MD:'maib',GE:'Bank of Georgia',KZ:'Halyk Bank',AM:'Ameriabank',TR:'İşbank',RS:'Raiffeisen banka',KG:'BakAi Bank'})){
 const p=build(profile(country,'LT',{destination:'LT',currency:'EUR'}),date);
 assert(p.ready&&p.today.book.banks.some(([name,url])=>name===bank&&url.startsWith('https://')),country+' '+bank);
}
for(const c of [...routes.ibLLC,...routes.ibIndia]){
 assert.equal(register.entity('IB',c),register.entities.IBUS,c);
 for(const id of [c,'RU','DE','RU+GE'])usETF(c,id,'IB','SEC 8-47257','contract');
 for(const id of ['BY','BY+RU','RU+BY',c+'+BY'])assert(!accessFor(profile(c,id)).candidates.includes('IB'));
}
for(const c of ['RU','BY','CN','UA','CA','AU','HK','JP','SG','VE','NG','AQ'])assert.equal(register.entity('IB',c),null,c);
{
 const v=profile('GE','RU',{moving:true,moveDate:'2028-07',future:'KZ',duration:30});
 const p=build(v,date);audit(v,p,true);
 assert.equal(p.future.access.residence,'KZ');
 assert(p.future.accounts.some(a=>a.key==='IB'));
 assert.equal(gate({...v,future:'BY'},2),'move-country');
}
// R99. Pro Fixed is charged abroad. At the December reference price, check
// the 1% cap on small tickets, the $1 minimum, then the per-share rate.
for(const capital of [3075,10500,1003000]){
 const v=profile('KZ','KZ',{exclusions:only('IB'),duration:30,currency:'USD',capital,net:1000});
 const p=build(v,date);audit(v,p,true);
 const fees=project(v,p).paths[1].first;
 const prices={VT:148.8,BND:70.74};
 const fee=p.m.pieces.filter(z=>z.broker).reduce((sum,z)=>{
  const dollars=p.m.amount*z.weight/100;
  return sum+Math.min(dollars*.01,Math.max(1,dollars/prices[z.id]*.005));
 },0);
 assert(Math.abs(fees.trade-fee)<1e-6,[capital,fees.trade,fee]);
 assert.equal(fees.fx+fees.account,0);
}
// R102. The address, custodian and security all refer to the same Invest channel.
const trading=require('../fixtures/t212-regions.json');
const ukInvest=trading.codes.slice(0,trading.entities[0].length);
const overseas=trading.codes.slice(-5);
for(const c of [...ukInvest,...overseas,'CH']){
 const uk=ukInvest.includes(c),only212={exclusions:only('T212')};
 assert.equal(register.entity('T212',c)?.code,uk?'FCA 609146':'10109603',c);
 for(const id of [c,'DE','RU+DE','BY+DE']){
  for(const years of [20,3]){
   const v=profile(c,id,{...only212,until:years,duration:years===3?0:30});
   const p=build(v,date);audit(v,p,true);
   const [a]=p.m.accounts;
   assert.equal(a.key,'T212');
   assert.equal(a.protection.scheme,uk?'FSCS':'EdW');
   assert(a.rows.every(z=>z.proof==='card'&&z.url.includes('trading-instruments/invest/')&&!z.fund.isin.startsWith('US')));
   for(const us of ['VT','BND','SGOV','FSKAX'])assert.equal(offer(v,p.today,'T212',us),null);
   stats.accounts++;stats.products+=a.rows.length;
  }
 }
 for(const id of ['RU','BY','RU+BY','US','FR+US']){
  const v=profile(c,id,only212);
  assert.equal(!gate(v,1),overseas.includes(c)&&!id.includes('US'),c+'/'+id);
  if(!overseas.includes(c))stats.stops++;
 }
 assert(gate(profile(c,'FR',{...only212,us:true}),1));
}
for(const c of ['NO','LI','IS',...overseas]){
 for(const permit of ['temporary','permanent']){
  const v=profile(c,'RU',{permit});
  assert.deepEqual(accessFor(v).candidates,['T212'],c);
  assert(build(v,date).ready);
  assert.equal(gate({...v,permit:'none'},1),'permit');
  assert.equal(gate({...v,permit:''},1),'permit');
  if(!overseas.includes(c))assert(gate({...v,citizens:['RU','BY']},1));
 }
}
for(const c of ['AU','MF','BL','PF','NC'])assert.equal(register.entity('T212',c),null,c);
// With two fund regimes, one channel must never inherit the other's listings.
for(const c of ['AE','RS','QA','MD','JE']){
 const v=profile(c,'DE',{currency:'USD',duration:30});
 const x=accessFor(v),home=x.candidates.find(k=>k!=='T212');
 assert(home&&x.candidates.includes('T212'));
 assert(offer(v,x,home,'VT')&&!offer(v,x,home,'VWRA'));
 assert(offer(v,x,'T212','VWRA')&&!offer(v,x,'T212','VT'));
 const missing=x.candidates.filter(k=>k!=='T212').flatMap(k=>flights.map(id=>k+'-'+id));
 const p=build({...v,unavailable:missing},date);
 assert(p.ready&&p.m.accounts.every(a=>a.key==='T212'),c);
 assert(p.m.pieces.some(z=>z.id==='AGGU'));
}
// R103. Hapi individual cash accounts, regular hours. Only whole-share purchases
// are included in the projection. No inheritance of Spanish or US domestic routes.
for(const c of routes.hapi){
 for(const id of [c,'LT','AR+DE'])usETF(c,id,'HAPI','SEC 8-70646','listed');
 const v=profile(c,c,{currency:'USD',duration:30,exclusions:only('HAPI')});
 const p=build(v,date);
 for(const z of p.m.accounts[0].rows){
  assert.equal(z.url,'https://hapi.trade/en/stock/'+z.id);
  assert(z.terms?.startsWith('https://help.hapi.trade/'));
 }
 const fees=project(v,p).paths[1].first;
 assert.equal(fees.trade,2.60,c); // opening orders + 12 monthly pairs
 const once={...v,net:1000};
 assert.equal(project(once,build(once,date)).paths[1].first.trade,.20,c);
 assert.equal(fees.account+fees.fx,0,c);
 for(const id of ['US','US+'+c,'BY','RU','RU+DE','BR+BY']){
  assert(gate({...v,citizens:id.split('+')},1),[c,id]);
 }
 assert(gate({...v,us:true},1));
}
for(const c of ['BO','CU','VE','NI','GY','HT','ES','US','FR','ARX']){
 assert.equal(register.entity('HAPI',c),null,c);
}
// R104. CHF listing, bond hedge and FINMA subfund are three separate facts.
// Changing residence must not carry the Swiss offer to the other side.
for(const [until,bond] of [[4,'IBTC'],[20,'VAGX']]){
 const v=profile('CH','CH',{currency:'CHF',until,duration:until===4?0:30});
 const p=build(v,date);audit(v,p,true);
 for(const id of ['VWRA_CH',bond]){
  const z=p.m.pieces.find(z=>z.id===id);
  assert(z&&z.broker==='T212'&&z.fund.ccy==='CHF'&&z.fund.venue==='SIX Swiss Exchange'&&z.url.endsWith(z.fund.ticker+'.CH'),id);
  for(const [country,passport] of [['CH','RU'],['CH','US'],['FR','FR'],['GB','GB'],['DE','CH'],['LI','LI']]){
   const w=profile(country,passport,{currency:'CHF'});
   const x=accessFor(w);
   for(const k of x.candidates)assert.equal(offer(w,x,k,id),null,country+'/'+passport+'/'+k);
  }
 }
 assert(!p.m.accounts.some(a=>a.key==='EXP'));
 const fallback=build({...v,exclusions:['T212']},date);
 assert(fallback.ready&&fallback.m.accounts.some(a=>a.key==='EXP'));
 assert(fallback.m.accounts.every(a=>a.rows.every(z=>z.fund.isin.startsWith('US'))));
 const noCHF=build({...v,unavailable:['T212-'+bond,'T212-VWRA_CH']},date);
 assert(noCHF.ready&&noCHF.m.pieces.every(z=>![bond,'VWRA_CH'].includes(z.id)));
 const move=build({...v,moving:true,future:'FR',moveDate:'2028-07'},date);
 assert(move.ready&&move.future.pieces.every(z=>![bond,'VWRA_CH'].includes(z.id)));
}
// R120. Funding is an optional bank transfer, not a commission on each ETF.
{
 const rates=require('../../dist/portfolio').expensesBook.brokers.HAPI.transfers;
 const prices={PE:[.0045,2.99],CO:[.0045,1.99],AR:[.0055,2.99],MX:[.0045,2.99],EC:[.015,1.99],CL:[.0055,2.99],DO:[.009,1.99]};
 // R123. The eight country articles list the same partner but separate terms.
 for(const c of ['BR','CR','GT','HN','PA','PY','SV','UY']){
  prices[c]=[.0065,2.99];
  assert.equal(rates[c]?.method,'Airtm',c);
  assert.equal(rates[c].maxUSD,['PA','PY'].includes(c)?100000:undefined);
 }
 assert.equal(new Set(Object.values(rates).map(r=>r.source)).size,15);
 assert.deepEqual(Object.keys(rates).sort(),Object.keys(prices).sort());
 for(const [c,fee] of Object.entries(prices)){
  assert(routes.hapi.includes(c));
  assert.deepEqual([rates[c].rate,rates[c].minUSD],fee,c);
  assert(rates[c].source.startsWith('https://help.hapi.trade/es/articles/'));
 }
 assert.equal(rates.EC.tax,.05);assert.equal(rates.EC.maxUSD,10000);
 assert.equal(rates.CO.maxUSD,30000);assert.equal(rates.MX.maxUSD,25000);
}
// R106. The EU outermost regions and overseas countries and territories
// use distinct securities regimes. The same French passport may yield either.
for(const c of ['GL','AW','BQ','CW','SX']){
 const v=profile(c,'FR'),p=build(v,date);audit(v,p,true);
 assert.equal(p.today.family,'US');
 assert(p.m.accounts.every(a=>a.key==='IB'&&a.protection.scheme==='SIPC'));
}
for(const c of overseas){
 const v=profile(c,'FR'),p=build(v,date);audit(v,p,true);
 assert.equal(p.today.family,'UCITS');
 assert(!p.today.candidates.includes('IB'));
}
// R107. IBUK introduces the principal investment account to IBLLC.
// Ring-fence all other contracts and avoid treating the DIFC office as a SIPC member.
for(const c of [...routes.ibPrincipal,...routes.ibDubai]){
 const via=routes.ibDubai.includes(c)?'DIFC':'IBUK';
 assert.equal(register.ibVia[c],via,c);
 assert.equal(register.entity('IB',c),register.entities.IBUS,c);
 for(const id of [c,'LT','RU','RU+GE'])usETF(c,id,'IB','SEC 8-47257','contract');
 for(const id of ['BY','BY+RU','RU+BY',c+'+BY','US','FR+US'])assert(!accessFor(profile(c,id)).candidates.includes('IB'));
}
for(const c of ['GB','AX','RU','UA','CA','IN','US','HK','KZ'])assert(!register.ibVia[c],c);
// R105. The monetary evidence is the precise document which sets the peg.
assert.equal(new URL(require('../../dist/portfolio').expensesBook.fx.anchors.SAR.source).pathname,
 '/country-commercial-guides/saudi-arabia-trade-financing');
// A fixed parity changes the currency of the bond sleeve. It never
// converts a local balance to USD or exempts a foreign-currency order from FX.
for(const [destination,currency,long,short] of [
 ['AE','AED','AGGU','IB01'],['QA','QAR','AGGU','IB01'],['BH','BHD','AGGU','IB01'],
 ['OM','OMR','AGGU','IB01'],['SA','SAR','AGGU','IB01'],['GI','GIP','AGBP','IGLS'],
 ['KW','KWD','EUNA','IBGS_AS']]){
 for(const until of [4,20]){
  const v=profile('FR','FR',{exclusions:only('T212'),currency,destination,until,duration:until===4?0:30});
  const p=build(v,date);audit(v,p,true);
  assert.equal(p.m.blocks.find(z=>z.kind==='bonds').id,until===4?short:long,currency);
  assert(project(v,p).paths[1].first.fx>0,currency);
 }
}
// R119. The financial rules and serving entity differ in these three jurisdictions.
for(const id of ['CN','RU','DE']){
 const macao=profile('MO',id),p=build(macao,date);
 audit(macao,p,true);
 assert.deepEqual(p.m.accounts.map(a=>a.key),['IB']);
 assert.deepEqual(build(profile('HK',id),date).m.accounts.map(a=>a.key),['EXP']);
 assert.equal(gate(profile('CN',id),1),'country');
 assert.equal(gate({...macao,moving:true,future:'CN',moveDate:'2028-07'},2),'move-country');
}
// R108. Country admission cannot substitute for individual exchange-control approval.
// R114, R116. The same condition applies to a future address in Barbados or Belize.
// R117. A suspension of retail remittances in Fiji differs from an approval requirement.
// R124. Foreign securities in WAEMU require authorisations and external funding.
// R131. Solomon Islands regulations prohibit an ordinary foreign portfolio purchase.
// R139. NBU rules refer to money sent from Ukraine, not a Ukrainian passport abroad.
for(const c of ['PL','LT','KZ','DE'])assert(build(profile(c,'UA'),date).ready,c+'/UA');
for(const c of ['WS','BB','BZ','FJ','SB','UA',...routes.waemu])for(const id of [c,'RU','AU']){
 const v=profile(c,id);
 assert(!accessFor(v).candidates.length&&gate(v,1),c+'/'+id);
 assert.equal(gate({...v,country:'AU',moving:true,future:c},2),'move-country');
}
// R133. Reset on 1 January. A plan funded in December does not also
// consume next year's deposits. The first monthly flow is one month later.
{
 const v=profile('NA','DE',{currency:'EUR',capital:95000,net:3000,expense:1000});
 const january=new Date(2027,0,1),december=new Date(2026,11,31);
 assert.equal(gate(v,5,december),'');
 assert.equal(gate(v,5,january),'allowance');
 assert(build(v,december).ready);
 assert.equal(build(v,january).stop,'allowance');
 assert.equal(gate({...v,moving:true,future:'DE',moveDate:'2027-06'},5,january),'');
 assert.equal(gate({...v,moving:true,future:'DE',moveDate:'2027-09'},5,january),'allowance');
 const home=profile('NA','NA',{housing:3,houseCountry:'NA',until:5,price:1600000,capital:1850000,
  net:170000,expense:1000,down:20,term:5,rate:5,cost:3});
 assert.equal(gate(home,5,december),'');
 assert.equal(gate({...home,until:6},5,december),'allowance');
 // Every country of spending, starting in each calendar month.
 const {codes,units}=require('./support.cjs');
 const rates=require('../../dist/portfolio').expensesBook.fx.rates;
 for(const d of codes){
  const w={...v,currency:units[d],destination:d};
  for(let m=0;m<12;m++){
   const amt=92000+2000*(11-m);
   const expected=amt/rates[w.currency]>2000000/18.9949?'allowance':'';
   assert.equal(gate(w,5,new Date(2027,m,15)),expected,[d,w.currency,m]);
  }
 }
}
// R126. The Namibian annual cash allowance is per resident. No uplift for
// an extra passport and no automatic use of the separate tax-cleared option.
{
 const v=profile('NA','NA+ZA',{capital:1981000});
 audit(v,build(v,date),true);
 assert.equal(gate(v,5,new Date(2027,0,1)),'');
 assert.equal(gate({...v,capital:1979001},5,date),'');
 assert.equal(gate({...v,capital:1981001},5,new Date(2027,0,1)),'allowance');
 assert.equal(gate({...v,capital:1981001},4,new Date(2027,0,1)),'');
 assert.equal(gate({...v,capital:2003001},4,date),'allowance');
 assert.equal(gate({...v,capital:2003000,until:0,duration:30},5,date),'');
 assert.equal(gate({...v,currency:'EUR',capital:125000},4,date),'allowance');
 assert.equal(gate({...v,currency:'ZAR'},5,date),'');
 assert.equal(gate({...v,country:'ZA',moving:true,future:'NA',moveDate:'2028-07',capital:5000000},5,date),'');
 assert.equal(gate({...v,country:'ZA',moving:true,future:'NA',moveDate:'2028-07',net:200000},5,date),'move-allowance');
 assert.equal(gate({...v,country:'ZA',moving:true,future:'NA',moveDate:'2050-07',net:200000},5,date),'');
 assert.equal(gate({...v,moving:true,future:'ZA',moveDate:'2027-01',capital:1980000},5,date),'');
}
// R127. NZ citizenship and NZD do not move a Niue address into Stake NZ.
for(const id of ['NZ','NU','RU+NZ']){
 const v=profile('NU',id);
 const p=build(v,date);audit(v,p,true);
 assert.equal(v.currency,'NZD');
 assert.deepEqual(p.m.accounts.map(a=>a.key),['IB']);
 assert.equal(p.m.accounts[0].protection.code,'SEC 8-47257');
}
// R132. Check the actual country selector, not location by currency.
for(const [c,currency,capital] of [['KI','AUD',100000],['KH','KHR',700000000],['KH','USD',120000]]){
 const v=profile(c,'RU',{currency,capital});
 const p=build(v,date);audit(v,p,true);
 assert.deepEqual(p.m.accounts.map(a=>a.key),['IB']);
 assert(p.m.accounts[0].rows.every(z=>z.fund.ccy==='USD'));
 assert.equal(gate({...v,country:'NZ',moving:true,future:c,moveDate:'2028-07'},2),'');
 assert(!accessFor({...v,citizens:['RU','BY']}).candidates.includes('IB'));
}
// R138. Liberian residents can budget in USD or LRD. The US listing belongs
// to the same US broker even when expenses are in local currency.
for(const currency of ['LRD','USD']){
 const v=profile('LR','DE',{currency});
 const p=build(v,date);audit(v,p,true);
 assert.deepEqual(p.m.accounts.map(a=>a.key),['IB']);
 assert(p.m.accounts[0].rows.every(z=>z.fund.ccy==='USD'));
 const moved=build({...v,country:'IE',moving:true,future:'LR',moveDate:'2028-07'},date);
 assert.equal(moved.future.accounts[0].protection.code,'SEC 8-47257');
}
// R111. A move requires an actual balance on the move date. The same
// nominal amount in COP and in EUR has very different purchasing power.
{
 const {high}=require('./support.cjs');
 const {expensesBook}=require('../../dist/portfolio');
 const v=profile('AT','AD',{...high,until:0,duration:45,capital:700000,draw:800,net:0,income:3,
  permit:'permanent',futurePermit:'permanent',future:'CO',moveDate:'2028-07',destination:'CO',currency:'COP'});
 const a=build(v,date);
 assert.equal(project(v,a).paths[1].empty,14);
 const small=build({...v,moving:true},date);
 assert(!small.ready&&!small.m);
 assert.equal(small.stop,'move-amount');
 const r=expensesBook.fx.rates.COP;
 const w={...v,capital:Math.round(v.capital*r),expense:Math.round(v.expense*r),draw:Math.round(v.draw*r),moving:true};
 const funded=build(w,date);audit(w,funded,true);
 assert.equal(funded.future.access.residence,'CO');
}
write('world',stats);
console.log('International account entities, exclusions, market access and charges',stats);

const sumRows=rows=>rows.reduce((a,b)=>a+b.value,0);
const dot=k=>'<i class="swatch" style="background:'+palette[k]+'"></i>';
function reserveBanks(plan){
 if(!plan.b.reserve)return [];
 return plan.today.book.banks
  .filter(([,,,limit])=>!limit||(Object.hasOwn(limit,a.currency)&&plan.b.reserve>=limit[a.currency]))
  .map(([name,url,proof])=>({name,url,proof}));
}
function blockName(b,m){
 if(b.deposit)return b.bank.bank+' · '+t('Накопительный счёт','Savings account');
 if(b.id==='XACTOBLIG')return t('Шведские облигации · SEK','Swedish bonds · SEK');
 if(b.kind==='cash')return t('Деньги на счёте','Cash');
 if(b.kind==='local')return countryName(a.destination);
 if(['SWEM','IS3N','SFENX'].includes(b.id))return t('Развивающиеся рынки','Emerging markets');
 if(['VXUS','FTIHX'].includes(b.id))return t('Мир без США','World ex US');
 if(['SWISX','EXUS'].includes(b.id))return t('Развитые рынки без США','Developed ex US');
 if(['VTI','VUAA','SWTSX','FSKAX'].includes(b.id))return t('Акции США','US stocks');
 if(b.id==='VXC')return t('Мир без Канады','World ex Canada');
 if(b.id==='VCN')return t('Акции Канады','Canadian stocks');
 if(b.id==='SWGL')return t('Развитые рынки','Developed markets');
 if(b.kind==='bonds'){
  const anchor=m.blocks.find(row=>row.id===b.id)?.anchor;
  if(anchor)return t('Гособлигации · ','Government bonds · ')+(anchor==='EUR'?t('еврозона','euro area'):anchor.length===2?countryName(anchor):anchor);
  if(b.id==='IBTC')return t('Облигации США · хедж CHF','US Treasuries · hedged to CHF');
  if(['EUNA','AGGH','VAGF','AGGU','VAGU','AGBP','VAGS','AGGS','VAGX','HLAG'].includes(b.id))return t('Облигации мира · хедж ','Global bonds · hedged to ')+({AGGU:'USD',VAGU:'USD',AGBP:'GBP',VAGS:'GBP',HLAG:'GBP',AGGS:'CHF',VAGX:'CHF'}[b.id]||'EUR');
 }
 if(b.id==='SWB')return t('Корпоративные облигации','Corporate bonds');
 return placeName(b.kind,m);
}
function riskText(values){
 return [t('акции','stocks'),t('облигации','bonds'),t('деньги','cash')].map((s,i)=>s+' '+percent(values[i])).join(' · ');
}
function scores(r){
 return [['Vanguard',r.vanguard],['Schwab',r.schwab],[t('Итого','Target'),[r.stocks,r.bonds,r.cash]]];
}
function modelExplanation(){
 return '<details class="extras" id="scores"><summary>'+t('Среднее двух анкет','Questionnaire average')+' · 50% Vanguard + 50% Schwab</summary><table><thead><tr><th></th><th>'+t('Акции','Stocks')+'</th><th>'+t('Облигации','Bonds')+'</th><th>'+t('Деньги','Cash')+'</th></tr></thead><tbody>'+displayedPlan.scores.map(([k,row])=>'<tr><th>'+k+'</th>'+row.map(w=>'<td>'+percent(w)+'</td>').join('')+'</tr>').join('')+'</tbody></table></details>';
}
function routeDetail(p){
 const f=p.fund;
 const place=f.type==='mutual'?t('Обычный фонд · прямая покупка','Mutual fund · direct purchase'):'ETF · '+f.venue;
 const execution=p.executionMic==='XGAT'?t(' · исполнение через Tradegate (XGAT)',' · routed via Tradegate (XGAT)'):'';
 return (f.active?t('Активное управление · ','Actively managed · '):'')+place+execution+' · '+f.ccy+' · '+(f.isin?'ISIN '+f.isin:'CUSIP '+f.identifier)+' · '+rateView(expensesBook.funds[p.id].pct/100)+t(' в год',' annually');
}
function shield(acc){
 const p=acc.protection;
 return p.name+' · '+p.scheme+' · '+p.code;
}
function transferTerms(row){
 const amount=n=>n.toFixed(2).replace('.',t(',','.'));
 const channel=row.method||t('Банковский перевод','Bank transfer');
 const fee=amount(row.rate*100)+'%'+t(', минимум $',', minimum $')+amount(row.minUSD);
 const range=row.maxUSD?t(` Перевод от $${row.minDeposit} до $${row.maxUSD}.`,` Transfer range $${row.minDeposit}–$${row.maxUSD}.`):'';
 const tax=row.tax?t(` У Banco Pichincha лимит $${row.pichinchaMax}. Отдельно взимается налог ISD ${row.tax*100}%.`,
  ` Banco Pichincha has a $${row.pichinchaMax} limit. An additional ${row.tax*100}% ISD tax applies.`):'';
 return channel+' · '+fee+'.'+range+tax+t(' Затраты на перевод в прогноз не входят.',' Transfer costs are excluded from the projection.');
}
function substitutions(m){
 const list=[];
 if(m.access.residence==='LR')list.push(t(
  'Либерия · перевод в USD через IB Liberia. Выдержите деньги на своём банковском счёте не менее 3 банковских дней до перевода. Источник условий от 6 июня 2024 года.',
  'Liberia · USD wire via IB Liberia. Keep the money in your bank account for at least 3 banking days before the wire. The transfer guidance is dated 6 June 2024.'));
 if(m.access.residence==='KH')list.push(t(
  'Камбоджа · перевод в USD через уполномоченный банк, например Canadia Bank. При вложении за рубеж от 100 000 USD подайте декларацию в Национальный банк Камбоджи до перевода.',
  'Cambodia · send USD through an authorised bank such as Canadia Bank. For an investment abroad of 100 000 USD or more, file a declaration with the National Bank of Cambodia before transferring funds.'));
 if(m.access.residence==='NA')list.push(t(
  'Намибия · 18+. Перевод в USD через уполномоченный банк. Расчёт предполагает, что общий лимит в 2 млн NAD на календарный год свободен. Лимит обновляется 1 января.',
  'Namibia · 18+. USD transfer via an authorised dealer. The calculation assumes the full NAD 2 million annual allowance is available. The limit resets on 1 January.'));
 if(m.accounts.some(a=>a.key==='HAPI')){
  const transfer=expensesBook.brokers.HAPI.transfers[m.access.residence];
  list.push(t(
  'Hapi Cash · 18+, паспорт или удостоверение личности, W-8BEN. Пополнение со своего счёта, зачисление в USD. Хранение у Apex Clearing. За покупку целых паёв в основную сессию — $0,10 за заявку. При положительном остатке меньше $100 без входа 60 дней возможна плата $4,99 в месяц. В прогноз она не включена.',
  'Hapi Cash · 18+, passport or photo ID, W-8BEN. Fund from your own account, credited in USD. Custody by Apex Clearing. Regular session whole-share purchases cost $0.10 per order. A positive balance below $100 with no login for 60 days may incur a $4.99 monthly fee, excluded from the projection.'));
  if(transfer)list.push(transferTerms(transfer));
 }
 if(m.accounts.some(a=>a.key==='STK')){
  if(m.access.residence==='NZ')list.push(t('Для Stake нужны местный банковский счёт на своё имя и гражданство Новой Зеландии или действующая виза. Для иностранного паспорта нужна заверенная копия.','Stake requires a local bank account in your name and New Zealand citizenship or a valid visa. Use a certified copy of an overseas passport.'));
  list.push(t('В Stake отключите передачу бумаг взаймы в Wall St → Settings → Trade Settings → Stock Lending Settings. На переданные взаймы бумаги защита SIPC может не распространяться.','In Stake turn off stock lending under Wall St → Settings → Trade Settings → Stock Lending Settings. SIPC protection may not apply to securities on loan.'));
 }
 if(m.accounts.some(a=>['HL','TD','ING'].includes(a.key)))list.push(t('Условия расчёта — одобрение счёта брокером и отсутствие персональных санкций.','The plan assumes account approval and no personal sanctions.'));
 if(m.accounts.some(a=>a.key==='HL'))list.push(t('HL Fund and Share Account · 18+, проживание и налоговое резидентство в Великобритании. Срок проживания или намерение остаться — от 12 месяцев.','HL Fund and Share Account · 18+, UK resident and UK tax resident. Stay or intended stay of at least 12 months.'));
 if(m.accounts.some(a=>a.key==='TD')){
  list.push(t('TD Direct Investing · Cash, без маржинального кредита. Для временных резидентов — заявка в отделении TD Canada Trust с паспортом, SIN и разрешением на работу или учёбу со сроком более 6 месяцев до окончания.','TD Direct Investing · Cash account, no margin. Temporary residents apply at TD Canada Trust with a passport, SIN and work or study permit valid for more than six months.'));
  if(m.pieces.some(z=>z.id==='VSC'))list.push(t('VSC · корпоративные облигации CAD, ориентир индекса 1–5 лет. Возможны убытки из-за кредитного риска.','VSC tracks a 1–5 year CAD corporate bond index. Credit risk can lead to losses.'));
 }
 if(m.pieces.some(z=>z.id==='HLST'))list.push(t('L&G Short Dated · корпоративные облигации с кредитным риском. Срок менее 5 лет короче рекомендованного фондом.','L&G Short Dated carries corporate credit risk. The fund recommends a holding period of at least five years.'));
 if(m.pieces.some(z=>z.broker==='HL'&&z.fund.type==='mutual'))list.push(t('Британские фонды HL · минимум £100 разово или £25 в месяц на фонд по Direct Debit.','HL UK funds · minimum £100 per lump sum or £25 a month per fund by Direct Debit.'));
 for(const z of m.hold.filter(z=>z.deposit)){
  const b=z.bank;
  list.push(t('Вместо коротких облигаций — накопительный счёт. В прогнозе считаем его деньгами. ','Savings replace short bonds and count as cash in the projection. ')+
   t(b.eligibility+' '+b.liquidity,'Domestic account and local onboarding conditions apply.')+' '+b.scheme+t(' · общий лимит на вкладчика в банке ',' · combined limit per depositor at this bank ')+money(b.cap,b.capCurrency)+'.');
 }
 if(m.accounts.some(z=>z.key==='IEG'))list.push(t('InvestEngine DIY GIA · от £100 на портфель и £1 на заявку. Нужны домициль в Великобритании и личный британский расчётный счёт.','InvestEngine DIY GIA · £100 minimum portfolio, £1 per order. Requires UK domicile and a personal UK current account.'));
 if(m.accounts.some(z=>z.key==='VF'))list.push(t('Vested Basic · перевод со своего индийского счёта. Хранение у DriveWealth. TCS — аванс налога, в прогноз не входит.','Vested Basic · fund from your Indian bank. DriveWealth custody. The projection excludes the TCS tax advance.'));
 if(m.accounts.some(z=>z.key==='XTBPL'))list.push(t('XTB Polska · счёт OMI, только целые паи ETF. Исключены CFD и дробные права. Немецкие бумаги могут исполняться через KBC или внутри XTB.','XTB Poland · OMI, whole ETFs only. Excludes CFDs and fractional rights. German orders may execute via KBC or internally.'));
 if(m.blocks.some(z=>z.id?.startsWith('ETFB')))list.push(t('BETA · польский фонд FIZ. Для него нужен доступ к сложным инструментам и польскому KID. Стоимость облигаций меняется.','BETA is a Polish FIZ. Requires complex product access and Polish KID. Bond values fluctuate.'));
 if(m.shared)list.push(t('У Trading 212 и IBKR возможен общий хранитель.','Trading 212 and IBKR may share a custodian.'));
 if(m.pieces.some(z=>z.fund?.type==='mutual'))list.push(t('Для долей без доступного ETF выбраны обычные фонды. Покупка у брокера по сумме, без биржевой заявки.','Mutual funds cover allocations without an available ETF. Use a direct amount-based fund purchase.'));
 if(m.pieces.some(z=>z.id==='SWB'))list.push(t('Для облигаций нет доступного индексного фонда. SWB — активный фонд корпоративных облигаций Европы с кредитным риском.','No bond index fund is available. SWB is an active European corporate bond fund with credit risk.'));
 return list;
}
function availableControls(m){
 const other=new Set(a.unavailable||[]);
 const access={...m.access,candidates:m.access.venuePool};
 const keys=access.venuePool.filter(k=>anyProduct({...a,unavailable:[]},{...access,candidates:[k]}));
 // Rank even the unchecked accounts using the same concrete instruments as the plan.
 const blocks=m.blocks.map(b=>({...b,options:keys.filter(k=>b.id&&offer(a,access,k,b.id))}));
 const brokers=brokerOrder(access,blocks,keys).map(k=>{
  const selected=m.accounts.find(acc=>acc.key===k);
  const ir=access.book.primary.includes(k);
  const solo=keys.length>1&&build({...a,exclusions:keys.filter(x=>x!==k)}).ready;
  const detail=[ir?t('Приоритет IR','IR priority'):'',k==='SWED'?t('Обычные фонды','Mutual funds'):'',
    selected?t('В плане ','In plan ')+percent(selected.weight):''].filter(Boolean).join(' · ');
  return `<div class="brokerLine"><label><input type="checkbox" data-broker="${k}" ${a.exclusions?.includes(k)?'':'checked'}><span>${markets[k].name}${detail?'<small>'+detail+'</small>':''}</span></label>
  ${solo?`<button class="link" type="button" data-only="${k}" aria-label="${t('Только ','Only ')+markets[k].name}">${t('Только этот','Only this one')}</button>`:''}</div>`;
 }).join('');
 const pairs=[...new Set([...m.pieces.filter(z=>z.broker).map(z=>z.broker+'-'+z.id),...other])].map(pair=>{
  const [k,id]=pair.split('-'),f=listings[id]||register.mutual[id];
  if(!f||!keys.includes(k))return '';
  return `<label><input type="checkbox" data-pair="${pair}" ${other.has(pair)?'':'checked'}>${markets[k].name} · ${f.ticker} · ${f.venue||f.ccy}</label>`;
 }).join('');
 return `<details class="extras" id="alternatives"><summary>${t('Выбрать брокеров и фонды','Choose brokers and funds')} · ${t('вариантов','options')} ${keys.length}</summary>
 <p>${t('Отметьте, где готовы покупать. Распределим покупки между подходящими счетами из вашего списка.','Select the accounts you want to use. We allocate purchases among suitable accounts on your list.')}</p>
 <div class="brokers">${brokers}</div>
 ${a.exclusions?.length||other.size?button('restore',t('Вернуть автоматический подбор','Restore automatic selection'),'link'):''}
 <h3>${t('Разрешённые покупки','Allowed purchases')}</h3><div class="switches">${pairs}</div></details>`;
}
function routeContent(m,later){
 const name=later?moveTitle():t('План покупок','Purchase plan');
 const accounts=m.accounts.map(acc=>{
  const p=acc.protection,hk=acc.key==='EXP'&&m.access.residence==='HK';
  const fees=accountTariff(acc.key,m.access.residence);
  const ibIntl=acc.key==='IB'&&p.seat==='US'&&m.access.residence!=='US';
  const ibIndia=ibIntl&&m.access.residence==='IN';
  const introducer=ibIntl&&register.ibVia[m.access.residence];
  const open=acc.key==='LY'&&m.access.residence==='LT'?refs.lyLTEligibility:acc.key==='STK'?refs[markets.STK.country+m.access.residence]:acc.key==='EXP'?register.d[register.intl[m.access.residence]]:acc.key==='VBS'?register.d.vgstart:acc.key==='T212'?register.d.tgeo:acc.key==='SWED'?register.d.sw:refs[markets[acc.key].country];
  const links=[[open,t('Условия счёта','Account information')],[hk?register.d.hkCustody:introducer?register.d.ibuk:p.source,t('Защита активов','Investor protection')]];
  if(acc.key==='HAPI'){
   const d=register.d;
   const transfer=expensesBook.brokers.HAPI.transfers[m.access.residence];
   if(transfer)links.push([transfer.source,t('Стоимость перевода','Transfer fees')]);
   links.push([d.hpassport,t('Документы','Documents')],[d.hagr,t('Договор','Agreement')],[d.hfund,t('Пополнение','Deposits')],[d.hblocked,t('Ограничения','Restrictions')],[d.hfin,'FINRA · Apex Clearing']);
  }
  if(acc.key==='T212'){
   const d=register.d;
   links.push([d.tid,t('Документы','Documents')]);
   if(m.access.residence==='CH'){
    links.push([d.chFunds,'FINMA']);
    for(const z of acc.rows)if(z.fund.kid)links.push([d[z.fund.kid],'KID · '+z.fund.ticker]);
   }
   if(p.code==='FCA 609146')links.push([d.tukTerms,'Invest Terms'],[d.fcaCustody,t('Защита при хранении','Custody protection')]);
   if(p.code==='10109603')links.push([d.tdeTerms,'Invest Terms']);
  }
  if(ibIntl){
   const d=register.d;
   const entity=ibIndia?d.iboverseas1:introducer==='DIFC'?d.ibdubinfo:m.access.residence==='CH'?d.ibch1:d.ibroute;
   links.push([entity,t('Обслуживающая компания','Account entity')],
    [introducer?d.ibukterm:d.ibllcterm,t('Договор','Agreement')],[d.ibexch,t('Торговля ETF','ETF trading')]);
   if(introducer)links.push([d.ibukguide,'Principal Trading Account'],[d.ibukfee,'IBKR Pro Fixed']);
   if(introducer==='DIFC')links.push([d.ibdifc,'DIFC · IBUK']);
   if(m.access.residence==='LR')links.push([d.lrBank,'IB Liberia · Wire Transfers'],[d.lrTransfer,t('Условия перевода','Transfer terms')]);
   if(m.access.residence==='KH')links.push([d.khLaw,t('Валютный закон, статьи 5, 16 и 17','Foreign exchange law, articles 5, 16 and 17')],[d.khTransfer,'Canadia Bank · SWIFT']);
   if(m.access.residence==='KI')links.push([d.kiBank,'ANZ Kiribati · Telegraphic Transfer'],[d.kiForm,t('Форма перевода','Transfer form')]);
   if(m.access.residence==='NU')links.push([d.nuStatus,t('Статус Ниуэ','Niue’s status')],[d.nuBank,'Kiwibank · Niue'],[d.nuTransfer,t('Перевод в США','US transfer')]);
   if(m.access.residence==='NA')links.push([d.naTransfer,'BON 2026/01 · B.7(A)(i)']);
   if(ibIndia)links.push([d.ibcoinover,'Trading Overseas']);
   if(['GL','AW','BQ','CW','SX'].includes(m.access.residence))links.push([d.euOct,t('Статус территории','Territorial status')]);
  }
  if(hk)links.push([register.d.hkWire,t('Пополнение в USD','Funding in USD')]);
  if(acc.key==='EXP'&&m.access.us)links.push([hk?register.d.hkExpat:register.d.schwabexp,t('Гражданам США за рубежом','US citizens abroad')]);
  if(acc.key==='HL')links.push([refs.hlidentity,t('Документы','Documents')],[refs.hlfees,t('Тарифы','Fees')]);
  if(acc.key==='TD')links.push([refs.tdentry,t('Документы','Documents')],[refs.tdfees,t('Тарифы','Fees')]);
  if(acc.key==='STK')links.push([refs['stakeLend'+m.access.residence],'Stock Lending']);
  if(acc.key==='LY')links.push(m.access.residence==='LT'?[refs.lyLT,'Lietuvos bankas']:[refs.lyBE,'FSMA']);
  let tariffNumber=0;
  for(const url of fees.sources){
   if(introducer&&url===refs.ibfee)continue;
   if(acc.key==='IB'&&(p.seat==='IE'?[refs.ibfee,register.d.costibfx]:[register.d.costibeu,register.d.costibfxeu]).includes(url))continue;
   if(acc.key==='STK'&&!url.includes('/'+m.access.residence.toLowerCase()+'/'))continue;
   if(acc.key==='LY'&&!url.includes(m.access.residence==='LT'?'/lt-lt/':'/en-be/'))continue;
   if(!links.some(x=>x[0]===url))links.push([url,t('Тариф','Pricing')+(fees.sources.length>1&&!['STK','LY'].includes(acc.key)?' '+(++tariffNumber):'')]);
  }
  const rows=acc.rows.map(z=>{
   const links=[[z.url,t('Карточка фонда','Fund details')]];
   const expense=expensesBook.funds[z.id];
   if(z.fund.kid&&refs[z.fund.kid])links.push([refs[z.fund.kid],'KID']);
   if(expense.url!==z.url)links.push([expense.url,t('Расходы фонда','Fund costs')]);
   if(ibIntl)links.push([expensesBook.usClose.funds[z.id].url,t('Котировка','Quote')]);
   const link=expensesBook.fx.anchors[a.currency];
   if(link&&z.kind==='bonds'&&link.currency===z.fund.ccy&&['IB01','AGGU','VAGU','IGLS','AGBP','VAGS'].includes(z.id))
    links.push([link.source,t('Курс ','Exchange rate ')+a.currency+' / '+link.currency]);
   if(z.terms)links.push([z.terms,t('Условия торгов','Trading terms')]);
   return {id:z.id,kind:z.kind,ticker:z.fund.ticker,name:z.fund.name,weight:percent(z.weight),
    asset:blockName(z,m),detail:routeDetail(z),initial:mainAmount(m,z),
    monthly:m.add&&!monthlyOnly(m)?'+'+money(z.add)+perMo():'',links};
  });
  return {key:acc.key,name:hk?'Charles Schwab, Hong Kong, Ltd.':introducer?'Interactive Brokers · '+(introducer==='DIFC'?'DIFC → ':'')+'IBUK · Principal Trading Account · Cash':ibIntl?'Interactive Brokers · '+(ibIndia?'Trading Overseas · ':'')+'Cash · Pro Fixed':markets[acc.key].name,weight:percent(acc.weight),amount:accountAmount(m,acc),
   protection:p,rows,links,coverage:acc.limit?t('Лимит схемы до ','Scheme limit up to ')+money(acc.limit.cap,acc.limit.unit)+
     (p.scheme==='KDPW'?t(' · 100% первых €3 000 и 90% остатка до €22 000',' · 100% of the first €3,000 and 90% up to €22,000'):acc.limit.fraction<1?' · '+rateView(acc.limit.fraction):''):''};
 });
 const cash=m.hold.map(z=>[(z.deposit?z.bank.bank+' · '+z.bank.name:t('Оставить в банке','Keep in cash'))+' · '+percent(z.weight),bankAmount(z.value,z.add)]);
 const savingsLinks=m.hold.filter(z=>z.deposit).flatMap(({bank:b})=>[[b.url,b.bank],[b.insurance,b.scheme]]);
 return {name,later,accounts,cash,savingsLinks,notes:substitutions(m),
  intro:(later?t('Целевые суммы на дату переезда по базовому прогнозу. ','Targets at the move date under the base projection. '):'')+
   t('Счетов в плане — ','Accounts in plan — ')+accounts.length+t(', ориентир по капиталу — ', ', target by capital — ')+m.target+
   t('. По регионам (в плане / ориентир) — ','. By region (planned / target) — ')+
   m.regions.map(({region,count,goal})=>(region==='Europe'?t('Европа','Europe'):countryName(region))+' '+count+(goal?' / '+goal:'')).join(' · ')+'.',
  terms:t('Суммы до комиссий и конвертации. Остаток меньше цены пая переходит на следующий взнос. Одобрение счёта индивидуально. Рыночные убытки не застрахованы.','Before fees and conversion. Carry residual cash to the next contribution. Accounts are subject to approval. Market losses are not insured.')};
}
const linkList=links=>links.map(([url,label])=>ext(url,label)).join(' · ');
function routingView({name,later,accounts,cash,savingsLinks,notes,intro,terms}){
 return `<section class="panel ${later?'after':''}" id="${later?'future':'routes'}"><div class="sectionLine"><h2>${name}</h2><b>${t('Счетов · ','Accounts · ')+accounts.length}</b></div>
 ${intro?'<p>'+intro+'</p>':''}
 ${accounts.map(acc=>{
  const p=acc.protection;
  return `<div class="account"><div class="sectionLine"><h3>${acc.name}</h3><b>${acc.weight} · ${acc.amount}</b></div>
  <p class="firm">${p.name} · ${ext(p.registry,p.scheme)} · ${p.code} · ${acc.coverage}</p>
  ${acc.rows.map(z=>`<div class="order" data-instrument="${z.id}" data-company="${acc.key}"><div><b>${dot(z.kind)}${z.ticker}</b><small>${z.weight} · ${z.asset}</small></div>
  <div><strong>${z.name}</strong><small>${z.detail}</small><small>${linkList(z.links)}</small></div>
  <div><b>${z.initial}</b><small>${z.monthly}</small></div></div>`).join('')}
  <p class="firm">${linkList(acc.links)}</p></div>`;
 }).join('')}
 ${savingsLinks.length?linkList(savingsLinks):''}
 ${cash.map(([name,amount])=>`<div class="reserve"><b>${name}</b><p>${amount}</p></div>`).join('')}
 ${notes.map(x=>'<p class="task">'+x+'</p>').join('')}
 <p class="fineprint">${terms}</p>
 ${later?'':availableControls(resultPlan.m)}</section>`;
}
function stopped(plan){
 const restore=a.exclusions?.length||a.unavailable?.length;
 return `<section class="panel halted"><h1 id="heading" tabindex="-1">${t('Подбор остановлен','No available plan')}</h1><p role="alert">${stopMessage(plan.stop)}</p><div class="resultActions">${previousChoice?button('undoSelection',t('Отменить последнее исключение','Undo last exclusion'),'soft'):''}${restore?button('restore',t('Вернуть счета и фонды','Restore brokers and funds'),'primary'):''}${mainButton()}</div></section>`;
}
const palette={world:'#1c54ee',local:'#89a3ff',bonds:'#1aa598',cash:'#efb347'};
const namesFor=()=>({world:t('Акции мира','Global shares'),local:t('Акции страны расходов','Local shares'),bonds:t('Облигации','Bonds'),cash:t('Деньги в банке','Bank cash')});
const placeName=(kind,m)=>kind==='local'?countryName(a.destination):namesFor()[kind];
const financialRow=(key,value)=>`<div class="ledger"><span>${key}</span><b>${value}</b></div>`;
const lines=items=>items.map(([k,v])=>financialRow(k,v)).join('');
const perMo=()=>t(' в месяц','/mo');
const mainButton=()=>button('edit',d.edit,'soft','pencil')+button('reset',d.reset,'plain','rotate-ccw');
const bankAmount=(v,s)=>s?(v?money(v)+' · +':'')+money(s)+perMo():money(v);
const monthlyOnly=m=>m.amount===0&&m.add>0;
const mainAmount=(m,z)=>monthlyOnly(m)?money(z.add)+perMo():money(z.value);
const accountAmount=(m,acc)=>mainAmount(m,{value:sumRows(acc.rows),add:acc.rows.reduce((s,p)=>s+p.add,0)});
function bankRows(plan,banks){
 const {b,h}=plan,rows=[];
 rows.push([t('Оставить в резерве','Keep as reserve')+' · '+b.months+t(' мес.',' mo'),money(b.reserve)]);
 if(b.reserve&&!banks.length)rows.push([t('Резервный счёт','Reserve account'),t('Текущий счёт','Existing bank account')]);
 if(h.allocated)rows.push([t('Отложить на квартиру и сделку','Set aside for purchase and costs'),money(h.allocated)]);
 if(h.liquid)rows.push([t('На финансовый портфель','Financial portfolio'),money(h.liquid)]);
 return rows;
}
function rateReference(c,unit){
 const r=mortgageRateFor(c,unit);
 const labels={ECB:t('ЕЦБ','ECB'),BoE:'Bank of England',BoC:'Bank of Canada',RBA:'RBA',
  Banxico:'Banxico · SF43426',BCE:'BCE · Inmobiliario',BCRP:'BCRP · PN07848NM',
  BCB:'Banco Central do Brasil · 20774',SSB:'Statistics Norway · 10729',RBNZ:t('RBNZ, фиксация на 2 года','RBNZ, 2-year fixed'),PMMS:t('Freddie Mac, 30 лет','Freddie Mac, 30-year fixed')};
 const url=r?.provider==='ECB'?'https://data.ecb.europa.eu/data/datasets/MIR/MIR.M.'+c+'.B.A2C.A.R.A.2250.'+unit+'.N':evidence[r?.provider];
 const reference=r?t('Ориентир по ставке ','Reference rate ')+rateView(r.value/100)+' · '+ext(url,labels[r.provider])+' · '+r.period:
  t('Для этой страны и валюты взят пример со ставкой 5%.','This country and currency use a 5% example rate.');
 const conversion=r?.effective?t(' · эффективная ставка ',' · effective annual rate ')+rateView(r.effective/100):'';
 const note=c==='LT'?t('Взнос 10% возможен для первого жилья, если у заёмщиков не было жилья последние пять лет.','A 10% deposit may apply to first-home buyers who have not owned a home in the last five years.'):'';
 return reference+conversion+(note?' · '+note:'');
}
function homeTitle(h){
 return (h.owned?t('Своё жильё','Your home'):t('Квартира','Apartment'))+' · '+countryName(h.c);
}
function homeData(h){
 if(h.owned){
  const rows=[
   [t('Рыночная стоимость жилья','Current home value'),money(h.price)],
   [t('Остаток ипотеки','Outstanding mortgage'),money(h.outstanding)],
   [t('Стоимость жилья за вычетом ипотеки','Home equity'),money(h.equity)],
   [t('Чистый капитал вместе с жильём','Net worth including your home'),money(h.netAssets)]
  ];
  if(h.equityShare!==null)rows.push([t('Доля жилья в чистом капитале','Home equity share of net worth'),percent(h.equityShare)]);
  if(h.over)rows.push([t('Накопить дополнительно до доли жилья 20%','Additional financial assets to reach 20% home equity'),money(h.over)]);
  return rows;
 }
 const rows=[[t('Предел цены без кредита','Cash price ceiling'),money(h.cashMax)]];
 if(h.limited)rows.unshift([t('Исходная цена выше лимита 20%','Requested price exceeds the 20% limit'),money(h.requested)]);
 if(h.loanMode&&h.cap)rows.push([t('Предел цены с ипотекой','Mortgage price ceiling'),money(h.max)]);
 if(h.loan)rows.push([t('Остаток после платежа','Savings after payment'),money(h.monthly)+perMo()]);
 if(h.loanMode)rows.push([t('Лимит платежа по бюджету','Monthly payment limit'),money(h.cap)+perMo()]);
 if(h.price){
  rows.push([t('Цена квартиры','Purchase price'),money(h.price)],[t('Расходы на сделку','Closing costs')+' · '+rateView(h.cost),money(h.fees)]);
  if(h.loan){
   rows.push([t('Первый взнос','Down payment')+' · '+rateView(h.down/h.price),money(h.down)],
   [t('Предел взноса для этой цены при доле жилья 20%','Maximum down payment at 20% home equity'),money(h.maxDown)],
   [t('Кредит на ','Loan term ' )+h.years+t(' лет',' yrs'),money(h.loan)],
   [t('Платёж при ','Payment at ')+rateView(h.rate/100),money(h.payment)+perMo()],
   [t('Проверка при ','Stress at ')+rateView(h.stress/100),money(h.stressPay)+perMo()]);
  }
  rows.push([t('Нужно собственных денег','Cash needed'),money(h.need)]);
   rows.push([t('Останется после сделки','Liquid assets left'),money(h.liquid)]);
   if(h.equityShare!=null){
    rows.push([t('Стоимость жилья за вычетом ипотеки','Home value less mortgage'),money(h.equity)],
     [t('Чистый капитал с учётом резерва','Net wealth including reserve'),money(h.netAssets)],
     [t('Доля жилья в чистом капитале','Home equity share of net worth'),percent(h.equityShare)]);
   }
 }
 return rows;
}
function homeContent(h){
 const common={name:homeTitle(h),rows:homeData(h)};
 if(h.owned)return {...common,notes:[t('Стоимость жилья учитываем в чистом капитале. На покупку фондов идут только финансовые активы за вычетом резерва.','Your home counts towards net worth. Fund purchases use financial assets after setting aside your reserve.')]};
 const src=[sourceByCountry[h.c],h.loanMode&&borrowing[h.c]?.source,euStates.includes(h.c)?'eu':'',euStates.includes(h.c)?'mort':'',h.c==='DE'?'de4':'',h.c==='CA'?'ca3':'',h.c==='AU'?'aurestr':''].filter(Boolean);
 const labels={nzland:'LINZ',eesti:'Eesti Pank',ltRLR:'Lietuvos bankas',fiLTC:'FIN-FSA',noLTV:'Finansdepartementet',seLTV:'Finansdepartementet',sg:'SLA',ru1:t('Банк России · ПДН','Bank of Russia'),kz2:'Отбасы банк',de4:'Sparkasse · '+t('Расходы','Fees'),de5:'Sparkasse',lt5:'Swedbank',uk:'MoneyHelper',ie:'Central Bank of Ireland',es2:'Banco de España',pt:'Banco de Portugal',us:'CFPB',au3:'MoneySmart',ca2:'FCAC',ca3:'CMHC',pl:'gov.pl',ae:'UAE',aurestr:'Foreign Investment',eu:t('Право покупки в ЕС','EU purchase rights'),mort:t('Ипотека в ЕС','EU mortgages')};
 const status=h.gate!=='domestic'?t('Бюджет покупки','Purchase budget'):!h.price?t('Бюджет поиска','Search budget'):h.loan?t('Платёж в пределах бюджета','Payment within budget'):t('Хватает своих денег','Cash covers the cost');
 const notes=[t('Доля жилья после вычета ипотеки ограничена 20% чистого капитала.','Net home equity is limited to 20% of net worth.')];
 if(h.loanMode)notes.push(rateReference(h.c,a.currency));
 notes.push(t('Расчёт бюджета по заданным условиям. Бюджет не гарантирует право покупки или выдачу кредита.','Budget scenario only. Purchase rights and loan approval are unverified.')+' '+[...new Set(src)].map(k=>ext(evidence[k],labels[k])).join(' · '));
 return {...common,status,notes};
}
function homePanel({name,rows,status,notes}){
 const title='<h2>'+name+'</h2>';
 return `<section class="panel homePlan">${status?'<div class="sectionLine">'+title+'<b>'+status+'</b></div>':title}
 <div class="metrics">${lines(rows)}</div>
 ${notes.map(note=>'<p class="fineprint">'+note+'</p>').join('')}</section>`;
}
function moveTitle(){return new Intl.DateTimeFormat(lang,{month:'long',year:'numeric'}).format(new Date(a.moveDate+'-01T12:00:00'))+' · '+countryName(a.future)}
// A single snapshot feeds the two renderers. Only the screen has editing controls.
let displayedPlan;
function planContent(plan){
 const {m,b,h}=plan,banks=reserveBanks(plan);
 const tags=[countryName(a.country),countryName(a.destination),a.currency];
 return {title:t('Ваш портфель','Your portfolio'),tags:`${t('Резидентство · ','Residence · ')+tags[0]+'　 '+t('Расходы · ','Spending · ')+tags[1]+' · '+tags[2]}`,
  cashflow:`${num(a.until)?(m.add?(t('Пополнять портфель на ','Contribute '))+money(m.add)+perMo():b.deficit?t('До начала выплат снимать по ','Until planned withdrawals draw ')+money(b.deficit)+perMo():t('Без ежемесячных пополнений','No monthly contributions')):t('Начать снятия сейчас','Start withdrawals now')}${h.planned&&h.loan?t(' после платежа по ипотеке',' after mortgage service'):''}`,budget:bankRows(plan,banks),banks,scores:scores(plan.r),
  local:localRows(m),housing:h.active?homeContent(h):null,routes:[m,plan.future].filter(Boolean).map((value,i)=>routeContent(value,i>0)),
  allocation:m.blocks.map(z=>({kind:z.kind,label:blockName(z,m)+' · '+percent(z.weight),amount:mainAmount(m,z)}))};
}
function resultPage(){
 displayedPlan=currentChart=null;
 const plan=resultPlan=build(a);if(!plan.ready)return stopped(plan);
 previousChoice=null;
 const {b,h,m}=plan;
 const view=displayedPlan=planContent(plan);
 return `<article class="result"><section class="summary panel">
 <div class="summaryHead"><div><p class="eyebrow">${t('План действий','Action plan')}</p><h1 id="heading" tabindex="-1">${view.title}</h1></div>${button('print',d.print,'soft','download')}</div>
 <p class="tags">${view.tags}</p>
 <div class="dashboard">
  <div class="amount"><span>${t('На финансовый портфель','Investable assets')}</span><b>${money(m.amount)}</b>
  <div class="cashflow">${view.cashflow}</div></div>
  <div class="split" role="group" aria-label="${t('Целевые доли портфеля','Target holdings')}">
   ${view.allocation.map(z=>financialRow(dot(z.kind)+z.label,z.amount)).join('')}
  </div>
  <div class="assetStack" aria-hidden="true">${m.blocks.map(z=>`<i style="width:${z.weight}%;background:${palette[z.kind]}"></i>`).join('')}</div>
 </div>
 <div class="proofBar">
  <details id="totalDetails"><summary>${t('Из накоплений','From savings')} · ${money(b.total)}
   <span><span class="whenClosed">${t('Показать расчёт','Show breakdown')}</span><span class="whenOpen">${t('Свернуть','Collapse')}</span>${icon('chevron-down',16)}</span></summary>
   ${lines(view.budget)}
   ${view.banks.length?financialRow(t('Резервный счёт','Reserve account'),view.banks.map(({name,url,proof})=>(url?ext(url,name):name)+(proof?' · '+ext(proof,t('Источник','Source')):'')).join(' · ')):''}
  </details>
  <div class="resultActions">${mainButton()}</div>
 </div>
 ${modelExplanation()}${panelDetails(view.local,'concentration')}</section>
 ${view.housing?homePanel(view.housing):''}
 ${view.routes.map(routingView).join('')+simulationPanel(m)}
 <div class="resultActions bottom">${button('edit',d.edit,'soft','pencil')}${button('print',d.print,'primary','download')}</div></article>`;
}

const chartKeys=()=>t(['Слабый','Базовый','Сильный'],['Low','Base','High']);
const chartColors=['#c96518','#1c54ee','#298ec1'];
const chartValue=(v,unit=a.currency)=>money(Math.round(v),unit);
const shortValue=v=>new Intl.NumberFormat(lang,{notation:'compact',maximumFractionDigits:1}).format(v);
const rateView=v=>new Intl.NumberFormat(lang,{maximumFractionDigits:3}).format(v*100)+'%';
// A fractional currency unit cannot cover a whole unit of the purchase.
const wholeAvailable=n=>Math.floor(n+1e-8);
function purchaseRows(sim){
 const atGoal=sim.paths[1].points.at(-1);
 const rows=[
  [t('Стоимость покупки','Purchase price'),money(sim.purchase)],
  [t('Базовый прогноз к покупке','Base projection at purchase'),money(wholeAvailable(atGoal))],
  sim.gap?[t('Не хватает на покупку','Purchase shortfall'),money(sim.gap)]:
   [t('Хватает на покупку. Остаток','Covered. Remaining balance'),money(wholeAvailable(atGoal)-sim.purchase)]
 ];
 if(sim.extra)rows.push([t('Увеличить взнос на','Increase monthly savings by'),money(sim.extra)+perMo()]);
 return rows;
}
const chartTitle=()=>t('Как может измениться капитал','How your assets could change');
const scenarioLabel=(s,i)=>chartKeys()[i]+' · '+rateView(s.rate)+(s.rate!==s.after?' / '+rateView(s.after):'');
function simulationPanel(m){
 if(!num(a.until)&&!num(a.duration))return '<section class="panel"><h2>'+t('Снять сейчас ','Withdraw now ')+money(m.amount)+'</h2></section>';
 return `<section class="panel" id="simulation">
 <h2>${chartTitle()}</h2>

 <p>${t('Финансовый портфель в сегодняшних ценах. Без жилья и резерва.','Financial assets in today’s money, excluding your home and reserve.')} ${num(a.duration)?t('Снятия по ','Draw ')+money(num(a.draw))+perMo()+t(' в течение ',' over ')+num(a.duration)+t(' лет.',' years.'):''}</p>
 ${a.goal===1?'<div id="purchasePlan" class="metrics"></div>':''}
 <div id="chartArea">
 <div id="chartFigures"></div>
 <div id="plot"></div>
 <div class="scrub"><label for="point">${t('Год','Year')} <b id="yearNumber"></b></label><input id="point" type="range" min="0" name="point" max="140" value="0"></div>
 <div id="assetYear"></div>
 <div id="projectionNote"></div></div>
 <div id="netPlan"></div>
 <details class="extras"><summary>${t('Допущения и доходности','Assumptions and returns')}</summary><p>${chartDisclaimer()}</p>
 <table><thead><tr><th>${t('Актив','Asset')}</th>${chartKeys().map(s=>'<th>'+s+'</th>').join('')}</tr></thead><tbody>

 ${Object.keys(kindIndex).map(k=>`<tr><th>${placeName(k,m)}</th>${scenarioRates.map(q=>'<td>'+rateView(q[kindIndex[k]])+'</td>').join('')}</tr>`).join('')}</tbody></table></details></section>`;
}
function chartDisclaimer(){
 return t('Ставки условные, сверх инфляции. Взносы и выплаты в конце месяца. Доходности до расходов. Из прогноза вычтены комиссии, налоги и изменение курсов не учитываются.','Illustrative real rates with month-end cash flows. Rates are gross. Projections deduct costs and exclude tax and exchange-rate movements.')+
 (resultPlan.h.loan?t(' Платёж по новой ипотеке вычитается до погашения.',' New mortgage payments are deducted until maturity.'):'')+
 (resultPlan.h.queued?t(' Предполагаем, что отложенная сделка одобрена.',' Conditional purchases assume approval.'):'')+
 (resultPlan.future?t(' После переезда предполагаем переход к новому портфелю.',' We assume transition to the new portfolio on moving.'):'');
}
function drawChart(){
 const sim=currentChart||project(a,resultPlan),{years:y,spendingYears:duration,add,draw,principal}=sim;
 if(sim.purchase)$('#purchasePlan').innerHTML=lines(purchaseRows(sim));
 const end=y+duration;
 const at=Math.min(end,Number(forecast.point??end));
 const maximum=Math.max(1,...sim.paths.flatMap(o=>o.points))*1.07;
 currentChart={...sim,maximum,end};
 // Only a new result replaces the tables. Chart scrubbing and resize keep their open state.
 if(!$('#netPlan').childElementCount)renderNetPlan(sim);
 $('#point').max=end;$('#point').value=at;$('#yearNumber').textContent=at;
 const small=innerWidth<600,W=small?360:940,H=small?250:312,R=W-13,T=29,B=H-34;
 const labels=Array.from({length:5},(_,i)=>shortValue(maximum*i/4));
 const L=Math.max(small?71:102,12+Math.max(...labels.map(s=>s.length))*(small?7.5:9));
 const x=k=>L+(R-L)*k/end,yPos=n=>B-(B-T)*n/maximum;
 const label=(cx,cy,str,anc='middle',c='#536787')=>`<text x="${cx}" y="${cy}" font-size="${small?12:14}" text-anchor="${anc}" fill="${c}">${str}</text>`;
 const grid=Array.from({length:5},(_,i)=>`<path d="M${L} ${yPos(maximum*i/4)} H${R}" stroke="#dbe5f1"/>${label(L-9,yPos(maximum*i/4)+4,labels[i],'end')}`).join('');
 const ticks=Math.min(end,small?4:8);
 const time=Array.from({length:ticks+1},(_,i)=>Math.round(end*i/ticks)).map(u=>label(x(u),B+22,u)).join('');
 const series=sim.paths.map(p=>p.points.map((v,i)=>x(i).toFixed(2)+','+yPos(v).toFixed(2)));
 const onGoal=y&&duration;
 const focus=`<path d="M${x(at)} ${T} V${B}" stroke="#a1b7d2" stroke-dasharray="3,4"/>`;
 const goalLabel=t('Цель','Goal');
 $('#plot').innerHTML=`<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${t('Капитал по годам в трёх сценариях','Capital by year in three scenarios')}">
 ${onGoal?`<rect x="${x(y)}" y="${T}" width="${R-x(y)}" height="${B-T}" fill="#f3f6fb"/>`:''}${grid}${time}
 <polygon points="${[...series[2],...series[0].slice().reverse()].join(' ')}" fill="#dbe8ff" opacity=".62"/>
 ${onGoal?`<path d="M${x(y)} ${T-6} V${B}" stroke="#7584a7" stroke-dasharray="5 6"/>${label(x(y),T-12,goalLabel,x(y)>R-35?'end':'middle')}`:''}
 ${series.map((points,i)=>`<polyline stroke="${chartColors[i]}" stroke-width="${i===1?3.5:2.1}" points="${points.join(' ')}" stroke-linejoin="round" fill="none" ${i===1?'':'stroke-dasharray="6 3"'}/>`).join('')}${focus}
 ${sim.paths.map((p,i)=>`<circle cx="${x(at)}" cy="${yPos(p.points[at])}" r="4.3" fill="${chartColors[i]}" stroke="white" stroke-width="1.5"/>`).join('')}</svg>`;
 const amountAt=sim.purchase&&at===end?wholeAvailable:Math.round;
 $('#chartFigures').innerHTML=sim.paths.map((p,i)=>`<div><span style="color:${chartColors[i]}">${scenarioLabel(p,i)}</span><b>${money(amountAt(p.points[at]))}</b></div>`).join('');
 const base=amountAt(sim.paths[1].points[at]);

 const shown=sim.weightsAt(at*12);
 const m={...sim.modelAt(at*12),blocks:Object.keys(kindIndex).map((kind,i)=>({kind,weight:shown[i]})).filter(b=>b.weight>0)};
 const parts=splitAmount(base,m.blocks.map(b=>b.weight));
 $('#assetYear').innerHTML=`<b>${t('Базовый состав на выбранный год','Base holdings in selected year')}</b><div class="assetStack">${m.blocks.map(b=>`<i style="width:${base?b.weight:0}%;background:${palette[b.kind]}"></i>`).join('')}</div>
 <div class="baseParts">${m.blocks.map((b,i)=>`<span>${dot(b.kind)}${placeName(b.kind,m)} <b>${chartValue(parts[i])}</b></span>`).join('')}</div>`;

 const frame=sim.modelAt(at*12);
 if(resultPlan.h.active){
  const c=frame.concentration;
  const value=c.home+base*shown[1]/100;
  const full=base+resultPlan.b.reserve+homeAt(a,resultPlan.h,at*12);
  $('#assetYear').insertAdjacentHTML('beforeend','<p class="fineprint">'+t('Жильё и местные акции · ','Home and local stocks · ')+chartValue(value)+(full>0?' · '+rateView(value/full):'')+'</p>');
 }
 let note=y&&duration?t('К началу снятий через '+y+' г. — ','At year '+y+', before withdrawals — ')+chartValue(sim.paths[1].points[y])+'. ':'';
 if(resultPlan.h.loan)note+=t('Ипотека учтена в платежах. ','Mortgage payments included. ');
 const shortage=sim.paths.map((p,i)=>p.empty?chartKeys()[i]+t(' · дефицит с '+Math.ceil(p.empty/12)+'-го года. Не покрыто расходов на ',' · shortfall from year '+Math.ceil(p.empty/12)+'. Unfunded spending totals ')+chartValue(p.missing):'').filter(Boolean);
 const adjust=sim.paths[1].empty&&sim.spendingYears?(sim.extra?t('Чтобы покрыть снятия в базовом сценарии, увеличьте взнос на ','To cover withdrawals in the base case, increase contributions by ')+money(sim.extra)+perMo()+'. ':'')+(sim.maxDraw?t('Вариант без увеличения взноса — снимать до ','At the current contribution, limit withdrawals to ')+money(sim.maxDraw)+perMo()+'.':t('Без новых средств даже минимальные снятия не обеспечены.','Current funds cannot support regular withdrawals.')):'';
 currentChart.notices=[adjust,note,...shortage].filter(Boolean);
 $('#projectionNote').innerHTML=(adjust?'<p class="task tweak">'+adjust+'</p>':'')+'<p>'+note+'</p>'+shortage.map(s=>'<p class="shortage">'+s+'</p>').join('')+'<p class="fineprint">'+t('Сценарии условны. Фактический результат может выйти за эти границы.','Illustrative only. Actual outcomes may fall outside this range.')+'</p>';
}
window.addEventListener('resize',()=>{if(document.getElementById('plot'))drawChart()});
function localRows(m){
 const c=m.concentration;
 const label=t('Жильё и местные акции','Home and local stocks');
 const share=n=>c.total?rateView(n/c.total):'—';
 const rows=[[monthlyOnly(m)?t('Чистый капитал после первого взноса','Net worth after the first contribution'):t('Чистый капитал','Net worth'),chartValue(c.total)],
  [t('Ориентир · 20%','Target · 20%'),chartValue(c.goal)],
  [t('Жильё за вычетом долга','Local home equity'),chartValue(c.home)],
  [t('Отдельно в местных акциях','Dedicated local equity'),chartValue(c.stocks)],
  [label,share(c.home+c.stocks)]];
 if(c.excess)rows.push([t('Сверх ориентира · жильё сохраняем','Over target · keep the home'),chartValue(c.excess)]);
 if(c.bonds)rows.push([t('Местные облигации','Local bonds'),chartValue(c.bonds)]);
 if(c.deposits)rows.push([t('Накопительный счёт','Savings account'),chartValue(c.deposits)]);
 if(c.bonds||c.deposits)rows.push([t('Прямые вложения в стране расходов','Direct holdings in spending country'),share(c.direct)]);
 const notes=[t('Без разбивки мировых фондов по странам. Местные облигации и накопительный счёт в ориентир 20% не входят.','Excludes country holdings inside global funds. Local bonds and savings are outside the 20% target.')];
 if(c.desired>m.local&&m.local===0&&!c.excess)
  notes.push(m.short&&!num(a.duration)?t('До покупки не больше пяти лет. Вся доля акций остаётся в широком рынке.','The purchase is within five years. Keep the equity allocation in the broad market.'):t('Для отдельной местной доли нет подходящей покупки. Сумма остаётся в широком рынке.','No eligible dedicated local purchase. The amount stays in broad equities.'));
 const risk=m.blocked;
 if(m.accounts.length){
  rows.push([t('У одного брокера, максимум','Largest broker exposure'),percent(risk.broker)],
   [t('В одной юрисдикции, максимум','Largest jurisdiction exposure'),percent(risk.jurisdiction)]);
  if(risk.common)rows.push([t('У общего хранителя, до','Shared custody exposure, up to'),percent(risk.common)]);
  notes.push(t('Доли блокировки считаем от финансового портфеля по месту регистрации брокеров и известным связям хранения.','Freeze exposures use financial portfolio weights, broker jurisdictions and known custody links.'));
 }
 return {title:label+' · '+share(c.home+c.stocks),rows,notes};
}
function actionRows(sim){
 const panels=[];
 if(sim.schedule.length){
  const rows=[];
  for(const z of sim.schedule){
   const times=[...new Set(z.purchases.map(p=>p.month))];
   const first=z.purchases.filter(p=>p.month===times[0]);
   rows.push([markets[z.key].name,t('Месяцы ','Months ')+times.join(', ')]);
   for(const p of first)rows.push([(listings[p.id]||register.mutual[p.id]).ticker,chartValue(p.amount)]);
   const partial=z.purchases.filter(p=>p.month===times.at(-1));
   if(partial[0].amount!==first[0].amount)for(const p of partial)
    rows.push([t('Последний взнос · ','Final payment · ')+(listings[p.id]||register.mutual[p.id]).ticker,chartValue(p.amount)]);
   if(z.monthly>z.fees)rows.push([t('Экономия на сделках за полный год','Trading fees saved per full year'),chartValue(z.monthly-z.fees)]);
  }
  panels.push({title:t('Календарь покупок','Purchase calendar'),rows,notes:[
   t('Откладывайте взнос каждый месяц. Ниже суммы одной покупки на первый год или до переезда. Сначала пополняйте позиции с наибольшим отставанием от цели.','Save monthly. Amounts are per purchase for year one or until relocation. Fill the largest shortfalls first.'),
   t('Сравниваем интервалы 1, 3, 6 и 12 месяцев, комиссию и ожидание в деньгах. Ориентир по комиссии — 0,5%. Покупки не реже раза в год.','We compare 1, 3, 6 and 12 months, fees and time in cash. The fee target is 0.5%. Buy at least annually.')]});
 }
 const gap=sim.shortfall;
 if(gap.capital){
  const rows=[[t('Добавить сейчас','Add now'),chartValue(gap.capital)]];
  if(sim.extra)rows.push([t('Или увеличить взнос','Or increase contributions'),chartValue(sim.extra)+perMo()]);
  if(gap.delay)rows.push([t('Или отложить цель на','Or defer the goal by'),gap.delay+t(' г.',' yr')]);
  if(sim.spendingYears&&sim.maxDraw)rows.push([t('Или снизить снятия до','Or reduce spending to'),chartValue(sim.maxDraw)+perMo()]);
  panels.push({title:t('Как закрыть дефицит','Closing the gap'),rows,notes:[t('Отдельные варианты в базовом сценарии. Счета и доли пересчитаны для каждой суммы.','Alternatives in the base case. Accounts and weights are recalculated for each amount.')]});
 }
 if(sim.spendingYears){
  const rows=[];
  sim.adaptive.forEach((p,i)=>{
   const key=chartKeys()[i],first=p.changes[0];
   if(first)rows.push([key+t(' · год выплат ',' · withdrawal year ')+first.year,chartValue(first.to)+perMo()]);
   rows.push([key+t(' · остаток',' · remaining'),chartValue(p.value)]);
   if(p.missing)rows.push([key+t(' · дефицит',' · shortfall'),chartValue(p.missing)]);
  });
  panels.push({title:t('Если менять сумму снятий','Flexible withdrawals'),rows,notes:[t('График выше сохраняет выплаты. Здесь сравниваем отношение годовых выплат к капиталу с исходным. Раз в год при превышении на 20% уменьшаем выплаты на 10%, при снижении на 20% повышаем на 10%. Показаны первое изменение и итог.','The chart keeps spending fixed. This alternative reviews the withdrawal rate annually. Above 120% of the initial rate, cut spending by 10%. Below 80%, raise it by 10%. First change and outcome shown.')]});
 }
 return panels;
}
function panelDetails(panel,id){
 return '<details class="extras" id="'+id+'"><summary>'+panel.title+'</summary><p>'+panel.notes[0]+'</p>'+lines(panel.rows)+(panel.notes[1]?'<p class="fineprint">'+panel.notes[1]+'</p>':'')+'</details>';
}

function netSummary(sim){
 const {first,costs}=sim.paths[1],fee=t('Расходы в базовом сценарии','Base case costs');
 const costsRows=[['fund',t('Расходы фондов','Fund costs')],['custody',t('Хранение активов','Custody')],['account',t('Обслуживание','Account fees')],['trade',t('Сделки','Trading')],['fx',t('Обмен валют','Conversion')],['total',t('Всего','Total')]]
  .map(([k,label])=>[label,chartValue(first[k]),chartValue(costs[k])]);
 const brokers=new Set(sim.frames.flatMap(f=>f.m.accounts.map(x=>x.key)));
 const notes=[t('Расходы уже вычтены. Считаем покупку в начале, затем покупки по календарю и сделки на разницу долей.','Costs already deducted. Assumes an initial purchase, scheduled orders and trades for changes in target weights.')+
   t(' Тарифы на ',' Fees as of ')+expensesBook.date+t(', курсы за ', ', exchange rates for ')+expensesBook.fx.period+'.'];
 const unknown=new Set();
 for(const f of sim.frames)for(const acct of f.m.accounts){
  const c=f.m.access.residence;
  if(accountTariff(acct.key,c).custody==null)unknown.add(markets[acct.key].name+' ('+c+')');
 }
 if(unknown.size){
  costsRows[1][0]=t('Хранение · известные расходы','Custody · known costs');
  costsRows.at(-1)[0]=t('Всего по известным тарифам','Total known charges');
 }
 if(unknown.size)notes.push(t('Отдельная комиссия за хранение неизвестна и в расчёт не входит для ','Separate custody fees are unknown and excluded for ')+[...unknown].join(', ')+'.');
 if(resultPlan.future)notes.push(t('Смена резидентства с ','Change of tax residence from ')+countryName(a.country)+t(' на ',' to ')+countryName(a.future)+' · '+a.moveDate+'. '+t('Счета и покупки пересчитаны. Личные налоги до и после переезда в прогноз не входят.','Accounts and purchases are recalculated. Personal taxes before and after the move are excluded.'));
 if(brokers.has('HL'))notes.push(t('HL · плата платформы за позиции учтена один раз в хранении.','HL platform fee counted once under custody.'));
 const ibPlans=sim.frames.filter(f=>f.m.accounts.some(x=>x.key==='IB'));
 if(ibPlans.some(f=>f.m.access.residence==='US'))notes.push('IBKR Lite · US');
 if(ibPlans.some(f=>f.m.accounts.some(x=>x.key==='IB'&&x.protection.seat==='IE')))notes.push('IBKR Ireland · Fixed SmartRouting');
 if(ibPlans.some(f=>f.m.access.residence!=='US'&&f.m.accounts.some(x=>x.key==='IB'&&x.protection.seat==='US')))
  notes.push(t('IBKR Pro Fixed. Комиссии за целые паи оценены по ценам закрытия за ','IBKR Pro Fixed. Whole-share commissions use closing prices for ')+expensesBook.usClose.asOf+'.');
 if(brokers.has('VBS'))notes.push(t('Vanguard — стандартный тариф без скидки за электронные документы.','Vanguard uses the standard fee without e-delivery discounts.'));
 if(brokers.has('TD'))notes.push(t('TD — ежемесячное пополнение по поручению.','TD assumes pre-authorized monthly contributions.'));
 if(sim.frames.some(f=>f.m.accounts.some(x=>['SCH','EXP'].includes(x.key)&&accountTariff(x.key,f.m.access.residence).fx))&&a.currency!=='USD')notes.push(t('Для конвертации у Schwab взята верхняя граница тарифа 3%.','Schwab conversion uses the published upper bound of 3%.'));
 if(sim.frames.some(f=>f.prices.unpriced))notes.push(t('Для счетов без тарифа обмена предполагаем пополнение в валюте инструмента. Внешний обмен в сумму не включён.','For unpriced conversions we assume funding in the trading currency. External FX costs are excluded.'));
 if(sim.frames.some(f=>f.estimate))notes.push(t('При ограничении на покупку в будущем расходы оценены по последнему доступному набору фондов.','Where future subscriptions are restricted, cost estimates use the last available fund mix.'));
 const schedule=sim.frames.filter((f,i)=>{
  if(!i||f.month===resultPlan.move)return true;
  if(!sim.spendingYears&&f.month>=sim.years*12)return false;
  const prev=sim.frames[i-1].weights;
  return f.weights.some((w,j)=>w!==prev[j]);
 }).map(f=>{
  const label=f.month?f.month%12?f.month+t(' мес.',' mo'):t('Год ','Year ')+f.month/12:t('Сейчас','Now');
  const [world,local,bonds,cash]=f.weights;
  return [f.topUp?t('Следующие взносы','Later deposits'):label,world,local,bonds,cash];
 });
 return {fee,costsRows,notes,schedule,title:t('Ежегодная ребалансировка','Annual rebalancing'),
  hint:t('Раз в год верните портфель к указанным долям. Сначала направьте взносы в недостающие активы. В таблице показаны даты изменения цели и переезда.','Reset to target weights annually. Direct new savings to underweight assets first. Dates show changed targets and relocation.'),
  columns:[t('Период','Period'),t('Мир','Global'),t('Местные акции','Local stocks'),t('Облигации','Bonds'),t('Деньги','Cash')],periods:[t('Статья','Item'),t('Первый год','Year one'),t('Весь срок','Full term')]};
}
function renderNetPlan(sim){
 const {fee,costsRows,notes,schedule,title,hint,columns,periods}=netSummary(sim);
 const table=(labels,rows)=>'<table><thead><tr>'+labels.map(x=>'<th>'+x+'</th>').join('')+'</tr></thead><tbody>'+rows.map(r=>'<tr>'+r.map((v,i)=>i?'<td>'+v+'</td>':'<th>'+v+'</th>').join('')+'</tr>').join('')+'</tbody></table>';
 $('#netPlan').innerHTML=actionRows(sim).map((p,i)=>panelDetails(p,'action'+i)).join('')+'<details class="extras" id="rebalance"><summary>'+title+'</summary><p>'+hint+'</p>'+table(columns,schedule.map(([year,...w])=>[year,...w.map(percent)]))+'</details>'+
  '<details class="extras" id="costs"><summary>'+fee+' · '+costsRows.at(-1)[2]+'</summary>'+table(periods,costsRows)+'<p class="fineprint">'+notes.join(' ')+' '+ext(expensesBook.fx.source,t('Курсы валют','FX rates'))+'</p></details>';
}

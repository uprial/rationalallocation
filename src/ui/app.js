const $=q=>document.querySelector(q);
const main=$('#main'),dialog=$('#dialog');
let step=1,a={},editing=false,d;
const icon=(n,s=22)=>`<svg width="${s}" height="${s}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${icons[n]}</svg>`;
const textSafe=x=>String(x??'').replace(/[<>&"']/g,c=>'&#'+c.charCodeAt(0)+';');
const button=(act,txt,cls='plain',ico='')=>`<button type="button" class="${cls}" data-act="${act}">${ico?icon(ico,19):''}${txt}</button>`;
const ext=(url,title)=>`<a href="${url}" rel="noreferrer noopener" target="_blank">${title}</a>`;
const countryName=code=>code==='MULTI'?d.otherCountry:lang==='ru'&&code==='US'?'США':new Intl.DisplayNames(lang,{type:'region'}).of(code);
const money=(n,unit=a.currency)=>new Intl.NumberFormat(lang,{maximumFractionDigits:0}).format(n)+(unit==='MULTI'?'':' '+unit);
const percent=n=>new Intl.NumberFormat(lang,{maximumFractionDigits:1}).format(n)+'%';
let forecast={};
let backup, currentChart=null, resultPlan=null, previousChoice=null;
const revisit=new Set();
const pickCountry=()=>t('Выберите страну','Select country');
const futureMonth=()=>{const today=new Date();return new Date(Date.UTC(today.getFullYear(),today.getMonth()+1,1)).toISOString().slice(0,7)};
const resultStep=20;
const stepOrder=[1,2,0,3,4,5,6,7,8,9,10,11];
function flow(){
 return a.until!==undefined&&a.duration!==undefined&&num(a.until)<3&&num(a.duration)<6?
 stepOrder.slice(0,-2):stepOrder;
}
const count=()=>flow().length;
function labels(){
 d.titles=t(['Насколько устойчив ваш доход?','Страна и гражданство','Где будете тратить деньги?','Сколько остаётся каждый месяц?','Что у вас с жильём?','Для чего вы инвестируете?','Ваш опыт и горизонт','Что вы сделаете при падении?','Как вы обычно принимаете решения?','Какой разброс вам подходит?','Опыт и отношение к риску','Какой риск вам подходит?'],
 ['How stable is your income?','Residence and citizenship','Where will you spend your money?','How much do you save each month?','What are your housing plans?','What are you investing for?','Experience and holding period','What would you do in a downturn?','How do you make decisions?','Which range would you choose?','Experience and attitude to risk','Which risk would you accept?']);
 d.intros=t(['Доход сейчас и в будущем, включая зарплату и пенсию.','Укажите все гражданства. По этим данным подберём доступных брокеров и фонды.','В этой валюте будут все суммы. Смена валюты очистит поля с суммами.','Сначала выделим резерв, затем рассчитаем взнос в портфель.','Учитываем жильё отдельно от денег, которые можно вложить в фонды.','Выберите одну цель для этого портфеля.','Vanguard · Долгосрочные вложения и опыт с ценными бумагами.','Vanguard · Если такое уже случалось, выберите своё фактическое действие.','Vanguard · Насколько вы согласны с каждым утверждением?','Vanguard · Возможный результат за год при вложении 10 000 долларов.','Schwab · Отдельная шкала знаний и готовности к риску.','Schwab · Примеры условные, будущая доходность неизвестна.'],
 ['Your current and future income, including salary and pension.','Include all citizenships so we can match eligible brokers and funds.','All amounts use this currency. Switching it clears entered amounts.','We set aside a reserve before calculating your contribution.','We separate the home budget from investable funds.','Choose one goal for this portfolio.','Vanguard · Long-term investment plans and experience.','Vanguard · If this happened to you, use your actual response.','Vanguard · How strongly do you agree with each statement?','Vanguard · Hypothetical one-year outcomes on $10,000.','Schwab · Separate scales for knowledge and risk tolerance.','Schwab · These hypothetical outcomes are not forecasts.']);
}
function riskFields(i){
 const level=t(['Полностью не согласен','Не согласен','Скорее согласен','Согласен','Полностью согласен'],['Strongly disagree','Disagree','Somewhat agree','Agree','Strongly agree']);
 const act=t(['Продам всё','Продам часть','Оставлю как есть','Куплю ещё'],['Sell all','Sell some','Hold','Buy more']);
 const question=(k,label,options)=>select(k,label,options.map((x,j)=>[j,x]),t('Выберите ответ','Choose an answer'));
 switch(i){
 case 6:return question('holding',t('Сколько обычно планируете держать долгосрочную инвестицию?','How long do you intend to hold a long-term investment?'),t(['1–2 года','3–4 года','5–6 лет','7–8 лет','Больше 8 лет'],['1–2 years','3–4 years','5–6 years','7–8 years','Over 8 years']))+
 question('experience',t('Как оцените свой опыт с акциями, облигациями и фондами?','How experienced are you with stocks, bonds and funds?'),t(['Совсем нет опыта','Мало опыта','Некоторый опыт','Опытный инвестор','Очень большой опыт'],['Very inexperienced','Somewhat inexperienced','Somewhat experienced','Experienced','Very experienced']));
 case 7:return question('bond',t('Облигации потеряли 4% за два месяца','Bonds fell 4% in two months'),act)+question('reaction',t('Акции потеряли 31% за три месяца','Stocks fell 31% in three months'),act);
 case 8:return question('flight',t('При падении рынка я перевожу часть денег из рискованных активов в более надёжные.','When markets decline, I shift some riskier holdings to safer assets.'),level)+
 question('tip',t('Для покупки фонда мне хватило бы короткого разговора со знакомым или родственником.','A brief conversation with a friend or relative would be enough for me to invest in a fund.'),level)+
 question('smooth',t('Ради меньших колебаний я готов согласиться на более низкую доходность.','I prefer small fluctuations even if that means lower returns.'),level);
 case 9:return radios('range',['−164 $  /  +593 $','−1 020 $  /  +1 921 $','−3 639 $  /  +4 229 $'],t(['Малые колебания','Умеренные колебания','Сильные колебания'],['Low volatility','Moderate volatility','High volatility']));
 case 10:return question('knowledge',t('Насколько вы знакомы с инвестициями?','How much do you know about investing?'),t(['Нет знаний','Основы','Хорошие знания','Обширные знания'],['None','Limited','Good','Extensive']))+
 question('appetite',t('Какое соотношение риска и ожидаемой доходности вам подходит?','Which risk and expected return would you prefer?'),t(['Ниже среднего','На среднем уровне','Выше среднего'],['Below average','Average','Above average']))+
 question('owned',t('Какие активы у вас были? Выберите последний подходящий пункт.','What have you held? Choose the last applicable item.'),t(['Деньги и фонды денежного рынка','Облигации и фонды облигаций','Акции и фонды акций','Международные бумаги или фонды'],['Cash or money market funds','Bonds or bond funds','Stocks or stock funds','International securities or funds']));
 case 11:return question('stock25',t('За три месяца индексный фонд мировых акций в вашем портфеле подешевел на 25%. Что вы сделаете с паями фонда?','Your global equity index fund fell 25% in three months. What would you do with your fund units?'),act)+
 '<h3 class="rangeTitle">'+t('Выберите годовой диапазон','Choose a yearly range')+'</h3>'+
 radios('band',['A   −9.5%  /  +22.8%','B   −13.3%  /  +27.0%','C   −20.9%  /  +30.9%','D   −29.5%  /  +34.4%','E   −36.0%  /  +39.9%'].map(v=>lang==='ru'?v.replaceAll('.',','):v),[7.1,8.3,9.2,9.8,10.2].map(n=>t('В среднем ','Average ')+percent(n)));
 }
}
function stopMessage(code,residence=a.living||a.country){
 if(code.startsWith('move-'))return t('После переезда. ','After moving. ')+stopMessage(code.slice(5),a.future);
 const control=countryBook[residence]?.offshoreControl;
 if(code==='country'&&control){
  if(control==='BCEAO')return t('Для покупки иностранных бумаг через местный банк нужны разрешения и подтверждение, что не менее 75% суммы поступает из внешних источников. Для такой схемы нет готового плана.',
   'A local bank transfer to buy foreign securities requires authorisation and proof of at least 75% external funding. This funding arrangement is outside the model.')+
   ' '+ext(register.d.waemuRules,t('BCEAO, приложение 3, пункт 3','BCEAO, annex 3, item 3'));
  if(control==='NBU')return t('НБУ ограничивает переводы из Украины за границу. Разрешение на обычные платежи не распространяется на брокерские операции с кодом 6211. Для пополнения из украинского банка плана нет. Деньги, уже находящиеся за рубежом, в расчёт не входят.',
   'Ukraine restricts transfers out of the country. The ordinary payment exception excludes brokerage payments coded 6211. There is no plan for funding from a Ukrainian bank. The model excludes money already held abroad.')+
   ' '+ext(register.d.uaControl,t('Постановление НБУ № 18, пункт 14, подпункт 8','NBU Resolution 18, paragraph 14(8)'));
  if(control==='CBSI')return t('Центробанк Соломоновых Островов запрещает постоянным резидентам портфельные инвестиции за рубежом. Специальные разрешения в расчёт не входят.',
   'Solomon Islands exchange control rules prohibit overseas portfolio investment by permanent residents. Special authorisations are outside this model.')+
   ' '+ext(register.d.sbPolicy,t('Правила CBSI','CBSI policy'))+' · '+ext(register.d.sbControl,t('Статья 10','Regulation 10'));
  if(control==='SAFE')return t('Валюту, купленную в материковом Китае по стандартной личной квоте, нельзя направить на зарубежные ценные бумаги. Сценарий с деньгами за рубежом в расчёт не входит.',
   'Foreign currency bought under the standard individual quota in mainland China cannot fund overseas securities. This model does not cover money already held abroad.')+
   ' '+ext(register.d.cnControl,t('Правила SAFE, пункт 5','SAFE rules, item 5'));
  if(control==='RBF')return t('По правилам Резервного банка Фиджи от 1 января 2026 года переводы за рубеж для инвестиций частных лиц приостановлены.',
   'Under the Reserve Bank of Fiji rules effective 1 January 2026, transfers for offshore investment by individuals are suspended.')+
   ' '+ext(register.d.fjControl,t('Правила, часть 2','Rules, part 2'));
  const [authority,link,label]={
   CBS:[t('Центрального банка Самоа','Central Bank of Samoa'),register.d.wsControl,t('Правила, раздел V','Rules, section V')],
   CBBZ:[t('Центрального банка Белиза','Central Bank of Belize'),register.d.bzControl,t('Правила, статьи 15 и 28','Rules, sections 15 and 28')],
   CBB:[t('Центрального банка Барбадоса','Central Bank of Barbados'),register.d.bbControl,t('Правила валютного контроля','Exchange control rules')]
  }[control];
  return t(`Для зарубежных инвестиций нужно индивидуальное разрешение ${authority}. Для такого случая у нас нет готового плана.`,
   `Offshore investments require individual approval from the ${authority}. We have no plan for that case.`)+
   ' '+ext(link,label);
 }
 const dict={
  tax:t('Для нескольких налоговых резидентств нет подходящего счёта.','No supported account for multiple tax residences.'),
  cross:t('Для этой пары стран проживания и налогового резидентства нет подтверждённого счёта.','No supported account for this combination of address and tax residence.'),
  country:t('В базе нет брокера с нужной защитой счёта и фондами для этой страны и гражданства.','No broker with the required protection and funds matches this country and citizenship in our database.'),
  passport:t('В базе нет доступной пары брокера и фонда для этого гражданства и места жительства.','No broker and fund match this citizenship and residence in our database.'),
  permit:t('Для этого профиля нет доступного счёта без действующего ВНЖ в стране проживания.','This profile has no supported account without a valid permit in the country of residence.'),
  restricted:t('С этим ограничением в базе нет доступной покупки.','No purchase in our database fits this restriction.'),
  us:t('В базе нет подходящего счёта для налогового статуса США при проживании за рубежом.','No supported account for US tax status abroad.'),
  excluded:t('Все подходящие брокеры исключены.','All matching brokers are excluded.'),
  product:t('У подходящих брокеров нет подходящего фонда в каталоге.','No matching fund is listed at the eligible brokers.'),
  equity:t('Нет доступного набора фондов для всей доли акций.','No eligible funds cover the full stock allocation.'),
  bonds:t('Нет доступного фонда облигаций для этого срока и валюты.','No eligible bond fund matches this horizon and currency.'),
  india:t('Превышен годовой лимит LRS в Индии — 250 000 USD за период с апреля по март. В него входят начальный перевод и пополнения.','The Indian LRS limit is USD 250,000 from April to March including the opening transfer and contributions.')+' '+ext(refs.VFOpen,'LRS'),
  allowance:t('План превышает базовый лимит Намибии в 2 млн NAD. Лимит обновляется 1 января и включает стартовый перевод и взносы за тот же год. Отдельная инвестиционная квота требует разрешения NAMRA.',
   'This plan exceeds Namibia’s standard NAD 2 million allowance. The limit resets on 1 January and covers the opening transfer and contributions in the same year. The separate investment allowance requires NAMRA tax clearance.')+' '+ext(register.d.naTransfer,'BON 2026/01')+' · '+ext(register.d.naTax,'BON 2026/04'),
  amount:t('Суммы недостаточно для всех позиций портфеля.','The amount is too small to fund every holding.'),
  budget:t('После выделения резерва не остаётся средств для покупки фондов.','There is no investable cash after setting aside your reserve.'),
  housing:t('Покупка жилья занимает весь доступный бюджет.','The home purchase uses the available budget.'),
  time:t('При этих сроках нет денег или времени для вложений.','There is no investable amount or holding period for this goal.')
 };
 return dict[code]||dict.product;
}
const optionsByCountry=(multi=false)=>[...(multi?[['MULTI',d.otherCountry]]:[]),...regions.map(x=>[x,countryName(x)]).sort((a,b)=>a[1].localeCompare(b[1],lang))];
const unitFor=c=>units[c]||'';
function updateDefault(){
 const guessed=a.moving&&a.future?a.future:a.country;
 if(!a.manualCountry)a.destination=guessed==='MULTI'?'':guessed;
 if(!a.manualCurrency)a.currency=unitFor(a.destination);
 if(!a.manualHouse)a.houseCountry=a.destination==='MULTI'?'':a.destination;
 updateHousingDefaults();
}
function updateHousingDefaults(){
 if(a.houseCountry!==a.lastHouse){
  if(editing&&a.housing>=1)revisit.add(4);
  [a.down,a.cost]=defaultsFor(a.houseCountry).map(String);
  a.lastHouse=a.houseCountry;
  delete a.rate;
 }
 if(a.rate==null||a.rateCurrency!==a.currency){
  a.rate=String(defaultRate(a.houseCountry,a.currency));
  a.rateCurrency=a.currency;
 }
}
function numberField(name,label,hint='0',suffix=a.currency,decimal=false){
 return `<label class="field"><span>${label}${suffix?' · '+suffix:''}</span><input type="text" name="${name}" inputmode="${decimal?'decimal':'numeric'}" autocomplete="off" placeholder="${hint}" value="${textSafe(a[name])}"></label>`;
}
const duo=(...parts)=>'<div class="duo">'+parts.join('')+'</div>';
const info=s=>'<p class="note">'+s+'</p>';
function permitField(future=false){
 const status=residenceDocuments(passports(a),future?a.future:a.living||a.country,euStates,future?a.futurePermit:a.permit);
 if(['outside','citizen','eea'].includes(status))return '';
 return select(future?'futurePermit':'permit',future?t('ВНЖ в новой стране','Residence permit after moving'):t('ВНЖ в стране проживания','Residence permit where you live'),[
  ['temporary',t('Временный ВНЖ','Temporary permit')],['permanent',t('Постоянный ВНЖ','Permanent permit')],['none',t('Нет действующего ВНЖ','No valid residence permit')]],
  pickCountry());
}
function citizensArea(){
 const values=a.citizens||[''];
 return values.map((value,i)=>`<div class="citizen"><label class="field"><span>${t('Гражданство','Citizenship')}${values.length>1?' '+(i+1):''}</span><span class="select"><select name="citizen${i}" required><option disabled value="" ${!value?'selected':''}>${pickCountry()}</option>${optionsByCountry().map(([k,s])=>`<option value="${k}" ${k===value?'selected':''} ${value!==k&&values.includes(k)?'disabled':''}>${textSafe(s)}</option>`).join('')}</select>${icon('chevron-down',20)}</span></label>${values.length>1?`<button type="button" class="remove" data-act="omit${i}" aria-label="${t('Удалить гражданство ','Remove citizenship ')+ (i+1)}">${icon('x',19)}</button>`:''}</div>`).join('')+
 (values.length<regions.length?button('more',t('+ Добавить гражданство','+ Add citizenship'),'link plus'):'');
}
function fields(){
 const names=step===1||step===2||step===4?optionsByCountry():[];
 const country=(key,label)=>select(key,label,names,pickCountry());
 const cash=(key,label,hint)=>numberField(key,label,hint);
 switch(step){
 case 0:return radios('income',t(['Очень устойчивый','Устойчивый','Скорее устойчивый','Нестабильный','Очень нестабильный'],['Very stable','Stable','Somewhat stable','Unstable','Very unstable']),[3,3,6,9,12].map(n=>t('Резерв на '+n+' мес.',n+' months of reserves')));
 case 1:return '<div class="countriesRow">'+select('country',t('Налоговое резидентство','Tax residence'),optionsByCountry(true),pickCountry())+
 select('living',t('Страна проживания','Country of residence'),names,t('Та же страна','Same as tax residence'),true)+'</div>'+
 '<div id="citizens">'+citizensArea()+'</div><div id="permitBox">'+permitField()+'</div>'+
 check('us',t('Есть налоговый статус США, в том числе грин-карта','I have US tax status, including a green card'))+
 check('restricted',t('Мне ограничили покупку иностранных бумаг','I face restrictions on foreign securities'));
 case 2:{
 const currencies=[...new Set(['EUR','USD','GBP',...Object.values(units),...(Intl.supportedValuesOf?.('currency')||[])])];
 const currencyNames=new Intl.DisplayNames(lang,{type:'currency'});
 return check('moving',t('Планирую сменить налоговое резидентство','I plan to change tax residence'))+
 (a.moving?`<div class="inset">${select('future',t('Новое налоговое резидентство','New tax residence'),names.filter(x=>x[0]!==a.country),pickCountry())}
 <label class="field"><span>${t('Когда переедете','Move date')}</span><input type="month" name="moveDate" min="${futureMonth()}" value="${textSafe(a.moveDate)}" placeholder="YYYY-MM" required></label>${permitField(true)}${info(t('После переезда считаем эту страну и местом проживания.','We also use this as your new residential address.'))}</div>`:'')+
 select('destination',t('Страна расходов','Spending country'),optionsByCountry(true),pickCountry())+
 select('currency',t('Валюта расходов','Spending currency'),currencies.sort().map(x=>[x,x+' · '+currencyNames.of(x)]),t('Выберите валюту','Select currency'))+
 button('auto',t('Подставить по резидентству','Use residence defaults'),'link plus');
 }
 case 3:return cash('capital',t('Ваш финансовый капитал','Your financial assets'),'150 000')+
 info(t('Сложите деньги на счетах, наличные, вклады и рыночную стоимость ценных бумаг. Включите резерв. Недвижимость сюда не входит.','Include cash, bank balances, deposits, your reserve and the current market value of investments. Exclude real estate.'))+
 duo(cash('net',t('Доход на руки','Net monthly income'),'4 500'),cash('expense',t('Все расходы','Monthly spending'),'2 000'))+
 info(t('Суммы за месяц. Включите в расходы действующие платежи по кредитам и ипотеке. Если живёте на накопления, доход может быть нулевым.','Enter monthly amounts. Include current loan and mortgage payments in spending. Enter zero income if you live off savings.'))+
 '<div id="savingPreview" aria-live="polite"></div>';
 case 4:return radios('housing',t(['Нет своего жилья и не планирую покупать','Есть жильё в стране расходов, даже если ипотека ещё не погашена','Хочу купить за свои деньги','Рассматриваю новую ипотеку'],['I don’t own a home here or plan to buy one','I own a home in my spending country, with or without a mortgage','Buy with cash','Consider a new mortgage']))+
 (a.housing===1?`<div class="houseInputs">
 ${cash('homeValue',t('Рыночная стоимость жилья','Current home value'),'240 000')}
 ${cash('outstanding',t('Остаток ипотеки без будущих процентов','Outstanding mortgage principal'),'0')}
 <div id="repayment" ${num(a.outstanding)?'':'hidden'}>${duo(numberField('oldRate',t('Ставка текущей ипотеки','Existing mortgage rate'),'0','%',true),numberField('oldTerm',t('Осталось платить','Remaining term'),'20',t('лет','years')))}
 ${info(t('Для прогноза погашения долга. Без срока остаток считаем постоянным, без ставки — равномерное погашение.','For the debt projection. Without a term we hold debt constant. Without a rate we assume equal principal payments.'))}</div>
 ${info(t('Если ипотеки нет, оставьте второе поле пустым. Платёж уже учтён в расходах.','If the home is paid off, leave the second field blank. Payments are already in your spending.'))}
 <div id="homePreview" aria-live="polite"></div></div>`:'')+
 (a.housing>=2?`<div class="houseInputs">${country('houseCountry',t('Где покупать квартиру','Purchase country'))}
 ${duo(cash('price',t('Цена квартиры','Apartment price'),'250 000'),numberField('cost',t('Расходы на сделку','Closing costs'),'3','%',true))}
 ${a.housing===3?duo(numberField('down',t('Взнос от','Min. deposit'),'20','%',true),numberField('rate',t('Ставка в год','Annual rate'),'5','%',true),numberField('term',t('Срок кредита','Loan term'),'25',t('лет','years'))):''}
 ${a.housing===3?cash('existing',t('Из расходов за месяц — платежи по действующим кредитам','Of your monthly spending, current loan payments'),'0')+
 info(t('Нужны для расчёта лимита новой ипотеки. Второй раз их не вычитаем. Если кредитов нет, оставьте поле пустым.','This sets the limit for your new mortgage. These payments are counted once. Leave blank if you have no loans.'))+info(rateReference(a.houseCountry,a.currency)):''}
 <div id="homePreview" aria-live="polite"></div>
 ${info(t('Без цены покажем доступный бюджет. Расходы на сделку — оценка без комиссии агента. Укажите местные сборы и налоги для своего объекта.','Leave the price blank for a budget estimate. Closing costs exclude agent fees. Adjust the estimate for local fees and taxes.'))}
 </div>`:'');

 case 5:return radios('goal',t(['Регулярный доход от капитала','Крупная покупка'],['Regular income from investments','One large purchase']))+
 (a.goal===1?
  numberField('until',t('Через сколько лет планируете покупку','Years until purchase'),'5',null)+
  cash('purchase',t('Стоимость покупки в сегодняшних ценах','Purchase price in today’s money'),'50 000')+
  info(t('Укажите срок от 1 до 60 лет.','Enter 1 to 60 years.')+
   (a.housing>=2&&num(a.price)?t(' Покупку жилья из предыдущего шага уже учли.',' The home purchase from the previous step is already included.'):'')):
 a.goal===0?
  numberField('until',t('Через сколько лет начнёте снимать деньги','Years until withdrawals begin'),'0',null)+
  info(t('Для начала выплат сейчас укажите 0.','Enter 0 to start now.'))+
  '<fieldset class="years"><legend>'+t('Сколько лет будете снимать деньги','How long will withdrawals last?')+'</legend>'+
  [30,45,60].map(n=>`<label class="choice"><input type="radio" name="duration" value="${n}" ${a.duration===n?'checked':''}><strong>${n} ${t('лет','years')}</strong></label>`).join('')+'</fieldset>'+
  cash('draw',t('Сколько снимать из портфеля в месяц','Monthly withdrawals from your portfolio'),'2 000')+
  (a.housing===3&&planHousing(a).loan?info(t('Платёж по новой ипотеке добавим автоматически до конца её срока.','We add the new mortgage payment automatically until the loan ends.')):''):'');
 default:return riskFields(step);
 }
}
function previewSavings(){
 const el=$('#savingPreview');if(!el)return;
 const valid=['expense','net'].every(k=>/^\d{1,11}$/.test(String(a[k]??'').replace(/\s/g,'')))&&num(a.expense)>0;
 if(!valid){el.innerHTML='<span>'+t('Остаток в месяц','Monthly balance')+'</span><b>—</b>';return}
 const {net,expense,balance}=cashFlow(a),b=budget(a);
 const rate=net&&balance>0?' · '+percent(balance/net*100):'';
 el.classList.toggle('negative',balance<0);
 el.innerHTML=`<div><span>${balance<0?t('Не хватает в месяц','Monthly shortfall'):t('Откладываете в месяц','Monthly savings')}</span><b>${money(Math.abs(balance))}</b></div>
 <small>${money(net)} − ${money(expense)} = ${money(balance)}${rate}</small>
 <small>${t('Резерв на ','Reserve for ')+b.months+t(' мес.',' months')} · ${money(b.target)}</small>`;
}
function previewHome(){
 const el=$('#homePreview');if(!el)return;
 if(validate(4)){el.textContent='';return}
 const b=budget(a),h=planHousing(a,b);
 if(h.owned){
  el.innerHTML=financialRow(t('Стоимость жилья за вычетом ипотеки','Home equity'),money(h.equity))+
   financialRow(t('Чистый капитал вместе с жильём','Net worth including your home'),money(h.netAssets))+
   (h.over?financialRow(t('До доли жилья 20% нужно накопить ещё','Further savings to reach 20% home equity'),money(h.over)):'');
  return;
 }
 if(!Number.isFinite(h.max))return;
 el.innerHTML=financialRow(t('Предел цены при доле жилья до 20%','Price ceiling at up to 20% home equity'),money(h.max))+
  (h.limited?financialRow(t('Расчёт для покупки за','Revised purchase budget'),money(h.price)):'')+
  (h.loan?financialRow(t('Первоначальный взнос','Down payment'),money(h.down)):'')+
  (h.planned?financialRow(t('Расходы на сделку','Closing costs'),money(h.fees)):'')+
  (h.loan?financialRow(t('Платёж в месяц','Monthly payment'),money(h.payment)):'')+
  (h.equityShare!=null?financialRow(t('Доля жилья в чистом капитале','Home equity share of net worth'),percent(h.equityShare)):'')+
  (h.gap?financialRow(t('Не хватает для покупки','Purchase shortfall'),money(h.gap)):
    financialRow(h.loan?t('Останется после ипотеки в месяц','Monthly savings after mortgage'):t('Откладываете в месяц','Monthly savings'),money(h.monthly)));
}

// The thin lines at the edges share a small vector path generator. No image download.
const focusLines=`<svg class="wave" aria-hidden="true" focusable="false" viewBox="0 0 1480 530" preserveAspectRatio="none" stroke="currentColor" fill="none">${Array.from({length:28},(_,i)=>
 `<path d="M-12 ${104+i*9.5} C175 ${48+i*14} 170 ${345+i*3} 380 ${376+i*6} S610 ${454+i*5} 800 ${461+i*6} T1180 ${351+i*7} C1280 ${320+i*6} 1330 ${8+i*12} 1520 ${44+i*9}"/>`).join('')}</svg>`;

function render(focus=false,retainText=true){
 const drafts=!focus&&retainText?countryDrafts():new Map();
 closeCountry();
 d=content();
 labels();
 document.documentElement.lang=lang;
 document.title='Rational Allocation — '+t('подбор пассивного портфеля','passive portfolio planner');
 $('nav').ariaLabel=t('Меню','Menu');
 $('#nav').innerHTML=`<div class="resources">
  ${button('how',d.how,'nav-item')}
  <a class="nav-item brochure-link" href="brochure.html" target="_blank" rel="noopener noreferrer" hreflang="ru">${icon('book-open',17)}${t('Брошюра','Brochure (RU)')}</a>
 </div><div class="language">${icon('globe',18)}<select id="lang" aria-label="${t('Язык','Language')}"><option ${lang==='ru'?'selected':''}>RU</option><option ${lang==='en'?'selected':''}>EN</option></select>${icon('chevron-down',16)}</div>`;
 $('#foot').innerHTML=`<span>${icon('shield-check',16)}${t('Ответы не сохраняются после перезагрузки','Reloading clears your answers')}</span><span>${t('Не является индивидуальной инвестиционной рекомендацией','For education only. This is not individual investment advice.')}</span>`;
 if(step===resultStep){main.innerHTML=resultPage(); if($('#plot'))drawChart()}
 else main.innerHTML=`<section class="quiz">
  ${step===1?focusLines:''}
  <form class="question" novalidate>
   <div class="meta"><span>${t('Шаг','Step')} ${step+1} ${t('из','of')} ${count()}</span><span>${icon('clock-3',17)}${t('≈ 6 минут','≈ 6 minutes')}</span></div>
   <div class="progress" aria-hidden="true"></div>
   <div class="questionHead"><h1 tabindex="-1" id="heading">${d.titles[step]}</h1><p id="intro">${d.intros[step]}</p></div>
   ${fields()}
   <div id="stop" role="alert" hidden></div>
   <div class="error" id="error" role="alert"></div>
   <div class="actions">${editing?button('cancelEdit',t('Отмена','Cancel'),'soft'):step!==1?button('back',t('Назад','Back'),'soft'):''}
   <button class="primary" type="submit">${editing?t('Обновить результат','Update results'):step===flow().at(-1)?t('Получить рекомендацию','Show results'):t('Продолжить','Continue')}</button></div>
  </form></section>`;
 setupCountries(drafts);updateCount();previewSavings();previewHome();refreshGate();
 if(focus){
  const h=$('#heading');h?.focus({preventScroll:true});
  if(innerWidth<761&&step!==1&&step!==resultStep&&innerHeight<600){
    const y=$('.question').getBoundingClientRect().top+scrollY-8;
    window.scrollTo(0,Math.min(y,document.documentElement.scrollHeight-innerHeight));
  }else window.scrollTo(0,0);
 }
}
function select(name,label,options,placeholder,optional=false){
 return `<label class="field"><span>${label}</span><span class="select"><select name="${name}" ${optional?'':'required'}><option value="" ${optional?'':'disabled'} ${!a[name]&&a[name]!==0?'selected':''}>${placeholder}</option>${options.map(([value,txt])=>`<option value="${value}" ${String(a[name])===String(value)?'selected':''}>${textSafe(txt)}</option>`).join('')}</select>${icon('chevron-down',20)}</span></label>`;
}
function check(name,txt){return `<label class="check"><input type="checkbox" name="${name}" ${a[name]?'checked':''}>${txt}</label>`}
function radios(key,choices,hints=[],names=[],cls='compact'){
 return `<div class="options ${cls}" role="radiogroup" aria-labelledby="heading" aria-describedby="intro">`+choices.map((name,i)=>`<label class="choice">
 <input type="radio" name="${key}" value="${i}" ${a[key]===i?'checked':''}>${names[i]?`<span class="tile">${icon(names[i],26)}</span>`:''}
 <span class="label"><strong>${name}</strong>${hints[i]?'<small>'+hints[i]+'</small>':''}</span><span class="radio"></span></label>`).join('')+'</div>';
}
function updateField(el){
 const k=el.name;
 if(!k)return;
 if(k.startsWith('citizen')){
  (a.citizens??=[''])[Number(k.slice(7))]=el.value;return;
 }
 a[k]=el.type==='checkbox'?el.checked:el.type==='radio'||step>=6&&step<resultStep?Number(el.value):el.value;
}
function resetCurrency(old){
 if(!old||old===a.currency)return;
 if(editing){
  if(a.housing===1||a.housing===3&&num(a.existing)||a.housing>=2&&num(a.price))revisit.add(4);
  if(a.goal===1||num(a.duration)&&a.manualDraw)revisit.add(5);
 }
 delete a.manualDraw;
 for(const k of ['capital','expense','homeValue','outstanding','purchase','price','draw','net','existing'])delete a[k];
}
main.addEventListener('input',e=>{
 const el=e.target;
 if(el.name==='point'){forecast.point=el.value;drawChart();return}
 if(!el.closest('.question')||el.tagName==='SELECT'||['checkbox','radio'].includes(el.type))return;
 updateField(el);
 $('#error').textContent='';
 if(el.name==='draw')a.manualDraw=true;
 if(step===3)previewSavings();
 if(['capital','expense','price','net','purchase','until'].includes(el.name))updateCount();
 if(el.name==='outstanding'&&$('#repayment'))$('#repayment').hidden=!num(a.outstanding);
 if(step===4)previewHome();
 if(!el.dataset.search)refreshGate();
});
document.addEventListener('change',e=>{
 const el=e.target,k=el.name;
 if(el.id==='lang'){lang=el.value.toLowerCase();render();$('#lang').focus({preventScroll:true});return}
 if(el.closest('.question')){
  const old=a.currency;updateField(el);$('#error').textContent='';
  if(el.dataset.search)return;
  if(k==='country'||k==='living'||k.startsWith('citizen')){
   delete a.permit;
   if($('#permitBox'))$('#permitBox').innerHTML=permitField();
  }
  if(k==='country'&&a.future===a.country)delete a.future;
  if(['country','living','future'].includes(k)||k.startsWith('citizen'))delete a.futurePermit;
  if(k==='country'||k==='living'||k.startsWith('citizen')){a.unavailable=[];a.exclusions=[]}
  if(k==='destination'){a.manualCountry=true}
  if(k==='currency'){a.manualCurrency=true;updateHousingDefaults()}
  if(k==='houseCountry'){a.manualHouse=true;updateHousingDefaults()}
  if(['country','future','moving','destination'].includes(k))updateDefault();
  resetCurrency(old);
  if(k==='housing'){a.term??='25';updateHousingDefaults()}
  if(k==='duration')a.regularYears=a.duration;
  if(k==='goal')a.duration=a.goal===1?0:a.regularYears;
  if(k==='goal'||k==='housing'||k==='moving'||k==='future'||k==='destination'||k==='houseCountry'||k.startsWith('citizen')){
   const pos=(el.hidden?el.previousElementSibling:el).getBoundingClientRect().top;render();
   const other=$('[name="'+k+'"]'+(el.type==='radio'?':checked':''));
   const visible=other?.hidden?other.previousElementSibling:other;
   if(visible){if(!other.hidden)visible.focus({preventScroll:true});window.scrollBy(0,visible.getBoundingClientRect().top-pos)}
  }
  refreshGate();
  return;
 }
 if(el.dataset.broker||el.dataset.pair){
  const pair=!!el.dataset.pair,key=el.dataset.broker||el.dataset.pair,list=pair?'unavailable':'exclusions';
  previousChoice={list,values:a[list]||[],pair,key};
  a[list]=el.checked?(a[list]||[]).filter(x=>x!==key):[...(a[list]||[]),key];
  const pos=el.getBoundingClientRect().top;const opened=Array.from(document.querySelectorAll('details[open]')).map(z=>z.id).filter(Boolean);
  render();opened.forEach(id=>{if($('#'+id))$('#'+id).open=true});
  const focus=$('[data-'+(pair?'pair':'broker')+'="'+key+'"]');
  if(focus){window.scrollBy(0,focus.getBoundingClientRect().top-pos);focus.focus({preventScroll:true})}
  else if($('.halted'))$('#heading').focus();
 }
});
function showStop(code){
 const panel=$('#stop');if(!panel)return;
 panel.hidden=!code;panel.innerHTML=code?'<strong>'+t('Подбор остановлен','No available plan')+'</strong><span>'+stopMessage(code)+'</span>'+button('reset',d.reset,'link'):'';
 const submit=$('button[type=submit]');submit.disabled=!!code;
 if(code)submit.textContent=t('Нет подходящего плана','No matching plan');
 else updateCount();
}
function refreshGate(){
 if(!$('.question'))return;
 const complete=a.country&&a.citizens?.length&&a.citizens.every(Boolean);
 let code='';
 if(step===1&&a.restricted)return showStop('restricted');
 if(step===1&&barredPassport(passports(a)))return showStop('passport');
 if(step===1&&!complete&&a.country){
  const known=passports(a);
  code=gate({...a,citizens:known.length?known:[a.country],permit:'temporary'},1);
 }
 if(complete){
  if(step===1){
   if(!$('#permitBox select')||a.permit||a.restricted)code=gate(a,1);
   else if(gate({...a,permit:'temporary'},1))code=gate({...a,permit:'temporary'},1);
  }else if(step===2){
   code=gate({...a,futurePermit:a.futurePermit||'temporary'},2);
  }else if(step>=5&&!validate(5)){
   code=possibleStop(a);
  }else if([3,4].includes(step)&&!validate(step)){
   code=gate(a,step);

  }
 }
 showStop(code);
}
function updateCount(){
 if(!$('.question'))return;
 const groups=t(['Профиль','Бюджет','Цель','Риск'],['Profile','Budget','Goal','Risk']);
 const stage=step===1||step===2?0:step<5?1:step===5?2:3;
 $('.meta span').textContent=t('Шаг ','Step ')+(flow().indexOf(step)+1)+' / '+count()+' · '+groups[stage];
 $('.progress').innerHTML=groups.map((label,i)=>'<span class="'+(i<stage?'complete':i===stage?'current':'')+'">'+label+'</span>').join('');
 $('button[type=submit]').textContent=step===flow().at(-1)?t('Получить план','Show plan'):editing?t('Пересчитать','Recalculate'):t('Продолжить','Continue');
}
function validate(i){
 const answer=t('Выберите ответ.','Select an answer.');
 const country=t('Заполните все страны и гражданства.','Fill in all countries and citizenships.');
 function numeric(k,min=0,max=99999999999,optional=false,decimal=false){
  const s=String(a[k]??'').replace(/\s/g,'');
  return optional&&!s||((decimal?/^\d{1,3}([.,]\d{1,3})?$/:/^\d{1,11}$/).test(s)&&num(s)>=min&&num(s)<=max);
 }
 switch(i){
 case 0:if(a.income==null)return answer;break;
 case 1:if(!a.country||!a.citizens?.length||a.citizens.includes(''))return country;
 if($('#permitBox select')&&!a.permit&&step===1)return answer;
 if(a.citizens.length!==passports(a).length)return t('Выберите разные гражданства.','Choose distinct citizenships.');break;
 case 2:if(a.moving&&(!a.future||a.future===a.country||!/^\d{4}-(0[1-9]|1[012])$/.test(a.moveDate)||inMonths(a.moveDate)<1||inMonths(a.moveDate)>600))return t('Укажите новую страну и будущий месяц в пределах 50 лет.','Choose a different country and a future month within 50 years.');
 if(step===2&&$('[name=futurePermit]')&&!a.futurePermit)return answer;
 if(!a.destination||!a.currency)return t('Укажите страну и валюту расходов.','Choose a spending country and currency.');break;
 case 3:if(!numeric('capital')||!numeric('expense',1)||!numeric('net'))return t('Введите целые суммы до 11 цифр. Расходы должны быть больше нуля.','Use whole amounts up to 11 digits. Expenses must be positive.');
 break;
 case 4:if(a.housing==null)return answer;
 if(a.housing===1&&num(a.outstanding)&&(!numeric('oldRate',0,100,true,true)||!numeric('oldTerm',1,60,true)||num(a.oldRate)&&!num(a.oldTerm)))return t('Для ставки укажите срок от 1 до 60 лет.','Enter 1–60 years for a loan with a rate.');
 if(a.housing===1&&(!numeric('homeValue',1)||!numeric('outstanding',0,99999999999,true)))return t('Введите стоимость жилья больше нуля. Остаток ипотеки можно оставить пустым.','Enter a positive home value. The mortgage balance is optional.');
 if(a.housing===3&&!numeric('existing',0,num(a.expense),true))return t('Платежи по кредитам не могут превышать общие расходы.','Loan payments cannot exceed total spending.');
 if(a.housing>=2&&(!a.houseCountry||!numeric('price',1,99999999999,true)||!numeric('cost',0,60,false,true)))return t('Укажите страну и расходы от 0 до 60%. Цена должна быть положительной или пустой.','Choose a country, costs from 0 to 60% and a positive or blank price.');
 const yearsLimit=borrowing[a.houseCountry]?.maxYears;
 if(a.housing===3&&yearsLimit&&num(a.term)>yearsLimit)return t('Для этой страны расчётный срок до ','The term used for this country is up to ')+yearsLimit+t(' лет.',' years.');
 if(a.housing===3&&(!numeric('down',1,99,false,true)||!numeric('term',1,40)||!numeric('rate',0,60,false,true)))return t('Взнос от 1 до 99%, ставка от 0 до 60%, срок от 1 до 40 полных лет.','Deposit 1–99%, rate 0–60%, term 1–40 whole years.');break;
 case 5:
 if(a.goal==null)return answer;
 if(a.goal===1){
  if(!numeric('until',0,60)||!numeric('purchase',1))return t('Укажите срок от 1 до 60 лет и стоимость покупки больше нуля.','Enter a period of 1–60 years and a positive purchase price.');
 }else if(!numeric('until',0,60)||![30,45,60].includes(a.duration)||!numeric('draw',1))return t('Укажите, через сколько лет начнёте снимать деньги (от 0 до 60), выберите срок выплат и введите сумму больше нуля.','Enter a start in 0–60 years, select a withdrawal period and enter a positive amount.');
 break;
 default:{
  const required={6:['holding','experience'],7:['bond','reaction'],8:['flight','tip','smooth'],9:['range'],10:['knowledge','appetite','owned'],11:['stock25','band']};
  if(required[i]?.some(k=>a[k]==null||a[k]===''))return answer;
 }
 }
 return '';
}
main.addEventListener('submit',e=>{
 e.preventDefault();
 // Mobile form submission may precede the combobox blur event.
 openCountry?.field.blur();
 const invalid=$('[data-search][aria-invalid=true]');
 if(invalid){$('#error').textContent=t('Выберите страну из списка.','Select a country from the list.');invalid.focus();return}
 refreshGate();if(!$('#stop').hidden)return;
 const msg=validate(step);
 if(msg){$('#error').textContent=msg;return}
 if(step===1)updateDefault();
 if(step===3&&!a.manualDraw)a.draw=String(budget(a).deficit||num(a.expense));
 const steps=flow();
 if(editing||step===steps.at(-1)){
  revisit.delete(step);
  for(const i of steps){
   const code=[1,2,3,4,5].includes(i)?gate(a,i):'';
   if(validate(i)||code||revisit.has(i)){step=i;render(true);return}
  }
  step=resultStep;editing=false;backup=null;forecast={};
 }else step=steps[steps.indexOf(step)+1];
 render(true);
});
function methodology(){
 // Tier 0. First paragraph protected by tests/tier0.json and AGENTS.md.
 return '<p data-tier="0">'+t('Учтём гражданство, резидентство, капитал, недвижимость и терпимость к риску. Подберём доступных брокеров и фонды, рассчитаем доли и суммы покупок, оценим достижимость цели.','We consider your citizenship, residence, capital, property and risk tolerance. We identify available brokers and funds, calculate weights and purchase amounts, and assess whether your goal is within reach.')+'</p>'+
 '<ol class="howSteps">'+
 '<li>'+t('Укажите гражданства и страны проживания, налогового резидентства и расходов.','Enter your citizenships and countries of residence, tax residence and spending.')+'</li>'+
 '<li>'+t('Задайте цель и бюджет. Вычтем резерв и затраты на жильё.','Set a goal and budget. We deduct reserves and housing costs.')+'</li>'+
 '<li>'+t('Пройдите две анкеты о риске. Получите график покупок и прогноз в PDF.','Complete two risk questionnaires. Get a purchase schedule and projection in PDF.')+'</li>'+
 '</ol><p>'+t('Если полного плана нет, объясним почему.','If no plan works, we explain why.')+'</p>'+
 '<details class="methodology"><summary>'+t('Методика и источники','Methodology and sources')+'</summary>'+
 '<h3>Vanguard + Charles Schwab</h3><p>'+ext(evidence.vquest,'Vanguard Investor Questionnaire')+' · '+ext(evidence.schwab,'Schwab Investor Profile Questionnaire')+'</p>'+
 '<p>'+t('Для акций, облигаций и денег берём среднее двух анкет. Для покупки через 1–2 года Schwab учитывает только сроки. В вопросе о падении на 25% используем индексный фонд с исходными баллами.','We average stock, bond and cash weights. For purchases within two years Schwab uses only timing. The 25% decline example uses an index fund with unchanged scores.')+'</p>'+
 '<p>'+t('Ежегодно обновляем срок до цели. После начала выплат классы активов сохраняют доли. Отдельно моделируем гибкие выплаты.','We update time to goal annually. Class weights freeze when withdrawals begin. Flexible spending is modelled separately.')+'</p>'+
 '<h3>'+t('Выбор фондов','Fund selection')+'</h3>'+
 '<p>'+t('Сначала ищем ETF, затем обычные индексные фонды. Активный фонд допустим только для облигаций без индексного варианта.','We prefer ETFs, then index mutual funds. Active funds are a last resort for bonds only.')+'</p>'+
 '<p>'+t('Приоритет у фондов США, для резидентов Швейцарии с расходами во франках — у UCITS. Учитываем биржу, валюту и подтверждённые предложения брокеров.','US funds usually come first. Swiss residents spending francs get UCITS priority. We consider venues, currencies and broker listings.')+'</p>'+
 '<h3>'+t('Ориентиры Rial','Rial targets')+'</h3>'+
 '<p>'+t('Цель для жилья за вычетом ипотеки и отдельной доли местных акций вместе — 20% чистого капитала. При превышении жильё сохраняем. Местные акции ограничены долей акций и доступностью фонда. Для покупки в ближайшие пять лет их не выделяем.','Home equity and a dedicated local stock allocation together target 20% of net worth. Keep an existing home above target. Local stocks depend on equity budget and availability. We omit this allocation for purchases within five years.')+'</p>'+
 '<p>'+t('По возможности делим облигации поровну между мировым фондом и гособлигациями в валюте расходов. Для покупки через 1–3 года при отсутствии подходящего короткого фонда используем доступный накопительный счёт.','Where possible we split bonds equally between global and government funds in the spending currency. For purchases within three years, a local savings account may replace unavailable short bonds.')+'</p>'+
 '<h3>'+t('Брокеры и защита','Brokers and protection')+'</h3>'+
 '<p>'+ext(accountBook.source,'IR')+' · '+ext(evidence.rial,'Rial')+' · '+ext(register.d.sipcdb,'SIPC')+' · '+ext(register.d.icf,'EU')+' · '+ext(register.d.fscsinvest,'FSCS')+' · '+ext(register.d.cipfmembers,'CIPF')+'</p>'+
 '<p>'+t('Каждые пять лет расходов в инвестициях добавляем счёт. Порядок регионов — местный, США, Европа, США, Европа, местный. Совпадающие позиции объединяем. Близость выплат или ограничения доступа могут ускорить переход на одну ступень.','Every five years of invested expenses adds a slot. The sequence is local, US, Europe, US, Europe, local. Matching regional slots merge. Upcoming withdrawals or access restrictions can advance one step.')+'</p>'+
 '<p>'+t('Учитываем приоритеты IR, пересечения по хранению, переезд и лимиты защиты. Покупки планируем не реже раза в год.','We consider IR priorities, shared custody, relocation and coverage limits. Purchases occur at least annually.')+'</p>'+
 '<p>'+t('Компенсация при невозврате активов зависит от юридического лица и правил системы. Рыночные потери не покрываются.','Compensation for missing assets depends on the legal entity and scheme rules. Market losses are excluded.')+'</p>'+
 '<h3>'+t('Резерв и жильё','Reserve and housing')+'</h3>'+
 '<p>'+t('Резерв — 3–12 месяцев расходов. Жильё учитываем за вычетом ипотеки. При покупке ограничиваем эту долю 20% чистого капитала после расходов на сделку.','We reserve 3–12 months of expenses. New home equity after mortgage debt cannot exceed 20% of net worth after closing costs.')+'</p>'+
 '<p>'+t('Для новой ипотеки берём меньший лимит платежа — 80% свободного дохода или 35% дохода после налогов минус действующие платежи по кредитам.','Mortgage payments are capped at the lower of 80% of your surplus or 35% of net income less existing loan payments.')+'</p>'+
 '<p>'+t('Для проверки повышаем ставку на 2 п. п., в Норвегии на 3 п. п. Минимум в Канаде 5,25%, в Эстонии и Литве 6%, в Норвегии 7%.','We stress-test at 2 percentage points above your rate, 3 points in Norway. Minimum rates are 5.25% in Canada, 6% in Estonia and Lithuania, 7% in Norway.')+'</p>'+
 '</details><p class="fineprint">'+t('Ответы хранятся во вкладке до перезагрузки.','Answers stay in this tab until reload.')+'</p>';

}
function showEdit(){modal(d.edit,flow().map((i,n)=>button('goto'+i,'<span>'+(n+1)+'. '+d.titles[i]+'</span>'+icon('pencil',17),'review')).join(''))}
function modal(title,body){
 dialog.innerHTML=`<div class="modalHead"><h2 id="modalTitle">${title}</h2><button class="close" type="button" aria-label="${t('Закрыть','Close')}" data-act="close">${icon('x')}</button></div><div class="modalBody">${body}</div>`;
 if(!dialog.open)dialog.showModal();
 dialog.scrollTop=0;$('.close').focus({preventScroll:true});
}
document.addEventListener('click',e=>{
 const only=e.target.closest('[data-only]');
 if(only){
  const key=only.dataset.only,top=only.getBoundingClientRect().top;
  a.exclusions=resultPlan.m.access.venuePool.filter(k=>k!==key);
  render();
  if($('#alternatives')){
   $('#alternatives').open=true;
   const control=$('[data-only="'+key+'"]');
   if(control){window.scrollBy(0,control.getBoundingClientRect().top-top);control.focus({preventScroll:true})}
  }
  return;
 }
 const action=e.target.closest('[data-act]')?.dataset.act;
 if(e.target===dialog&&(!e.target.getBoundingClientRect||e.clientX<dialog.getBoundingClientRect().left||e.clientX>dialog.getBoundingClientRect().right||e.clientY<dialog.getBoundingClientRect().top||e.clientY>dialog.getBoundingClientRect().bottom)){dialog.close();return}
 if(!action)return;
 if(action.startsWith('omit')){
  const index=Number(action.slice(4)),drafts=countryDrafts(index);
  a.citizens.splice(index,1);delete a.permit;delete a.futurePermit;$('#permitBox').innerHTML=permitField();$('#citizens').innerHTML=citizensArea();setupCountries(drafts);refreshGate();return
 }
 if(action.startsWith('goto')){backup=structuredClone(a);revisit.clear();editing=true;step=+action.slice(4);dialog.close();render(true);return}
 switch(action){
 case 'more':{const drafts=countryDrafts();(a.citizens??=['']).push('');$('#citizens').innerHTML=citizensArea();setupCountries(drafts);refreshGate();$('#search-citizen'+(a.citizens.length-1)).focus();break}
 case 'auto':{const old=a.currency;a.manualCurrency=false;a.manualCountry=false;updateDefault();resetCurrency(old);render(false,false);break}
 case 'how':modal(d.how,methodology());break;
 case 'close':dialog.close();break;
 case 'back':step=flow()[flow().indexOf(step)-1];render(true);break;
 case 'undoSelection':{
  if(!previousChoice)break;
  const {list,values,pair,key}=previousChoice;
  a[list]=values;
  render();
  if($('#alternatives')){
   $('#alternatives').open=true;
   $('[data-'+(pair?'pair':'broker')+'="'+key+'"]')?.focus();
  }
  break;
 }
 case 'restore':previousChoice=null;a.exclusions=[];a.unavailable=[];render(true);break;
 case 'edit':showEdit();break;
 case 'cancelEdit':a=backup;backup=null;revisit.clear();editing=false;step=resultStep;render(true);break;
 case 'print':savePlan();break;
 case 'fallbackPrint':dialog.close();window.print();break;
 case 'reset':modal(t('Начать заново?','Start over?'),'<p>'+t('Текущие ответы и расчёты будут удалены.','This will clear your current answers and calculations.')+'</p><div class="actions">'+button('close',t('Отмена','Cancel'),'soft')+button('confirmReset',d.reset,'primary')+'</div>');break;
 case 'confirmReset':dialog.close();previousChoice=null;editing=false;revisit.clear();a={};forecast={};currentChart=null;displayedPlan=null;backup=null;resultPlan=null;step=1;render(true);break;
 }
});
render();

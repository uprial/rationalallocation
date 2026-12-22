const assert=require('node:assert/strict'),fs=require('fs');
const {build,project,markets}=require('../../dist/portfolio.js');
const {allocate,housing,budget,splitAmount}=require('../../dist/logic.js');
const date=new Date(2026,11,21);
const ref={...require('./support.cjs').base,income:0,country:'DE',living:'',citizens:['DE'],moving:false,destination:'DE',currency:'EUR',capital:230000,expense:2000,monthly:2300,housing:0,houseCountry:'DE',price:320000,down:20,cost:12,rate:5,term:25,net:6300,existing:200,until:20,duration:26,draw:2000,tolerance:4,reaction:2,experience:2,bond:2};
let cases=[],risk=0,loans=0,paths=0,orders=0;
const sum=(pieces,f)=>pieces.reduce((n,p)=>n+p[f],0);

const {audit,write,low,high}=require('./support.cjs');
function check(label,country,currency,options){
 const v={...ref,country,currency,citizens:[country],destination:country,houseCountry:country,...options};
 const p=build(v,date);audit(v,p);
 cases.push({label,v,stop:p.stop||'',brokers:p.m?.accounts.map(a=>a.key)||[]});
}
check('Ипотека на 25 лет','DE','EUR',{housing:3});
check('Аренда, без покупки','DE','EUR',{});
check('Жильё уже есть','DE','EUR',{housing:1});
check('Переезд через 8 мес.','ES','USD',{moving:true,moveDate:'2027-08',future:'US',destination:'US'});
check('Переезд через 32 мес.','ES','USD',{moving:true,moveDate:'2029-08',future:'US',destination:'US'});
check('Три гражданства','LT','EUR',{citizens:['LT','DE','US']});
check('Покупка за свои деньги','LT','EUR',{housing:2,price:150000,cost:7});
check('Переезд внутри ЕС','LT','EUR',{future:'DE',moving:true,moveDate:'2027-08',destination:'DE'});
check('Первый взнос 10%','IE','EUR',{housing:3,price:225000,down:10,cost:8});
check('Маленький резерв после запланированных расходов','US','USD',{capital:4000-3800});
check('Три брокера','US','USD',{capital:400000});
check('Краткосрочные облигации','US','USD',{until:4,duration:0});
check('Не хватает на жильё','CA','CAD',{housing:2,price:900000,cost:4});
check('Канадские ETF','CA','CAD',{});
check('Иностранный покупатель','CA','CAD',{citizens:['DE'],housing:3});
check('Вторичное жильё','AU','AUD',{citizens:['GB'],housing:2,price:180000});
check('Местные площадки','AU','AUD',{});
check('Расходы в фунтах','GB','GBP',{});
check('Ипотека, доход меняется','CH','CHF',{housing:3,income:1});
check('Расходы во Франции','FR','EUR',{});
check('Консервативный профиль','PT','EUR',{...low});
check('Покупка через год','IN','INR',{until:1,duration:0});
check('Паспорт Беларуси','PL','PLN',{citizens:['BY']});
check('Проверка допуска','RU','RUB',{});
check('Без нового риска','BY','BYN',{...low});
check('Расходы в долларах','KZ','USD',{});
check('Нужен резерв','GE','GEL',{capital:10000,income:2});
check('Нет местного листинга','JP','JPY',{});
check('Смена адреса','DE','EUR',{living:'PT'});
check('Ограничение на бумаги','NL','EUR',{restricted:true});
for(const houseCountry of ['DE','IE','CA','AU','LT','GB','RU','FR'])for(const rate of [0,2.25,5,20,60])for(const term of [1,5,25,40])for(const down of [1,10,20,50,99])for(const cost of [0,1.5,12,30])for(const existing of [0,300,2100,3000]){
 let v={...ref,housing:3,houseCountry,term,rate,down,cost,existing};
 let h=housing(v);
 assert(h.stressPay<=h.cap&&h.payment<=h.stressPay&&h.max>=h.cashMax);
 assert(h.down+h.loan===v.price&&h.need===h.down+h.fees);
 assert(housing({...v,price:h.max}).gap===0);
 assert(housing({...v,price:h.max+1}).gap>0);
 assert(housing({...v,price:h.cashMax,housing:2}).gap===0&&housing({...v,price:h.cashMax+1,housing:2}).gap>0);
 loans++;
}
for(const c of cases)for(const destination of ['US','GB','DE','LT','FR','AU','CA','PL'])for(const currency of ['EUR','USD','CAD','AUD','JPY','GBP'])for(const capital of [0,6000,6600,125999,300000,99999999999]){
 const v={...c.v,capital,destination,currency};
 audit(v,build(v,date));orders++;
}

assert.equal(loans,12800);assert.equal(orders,8640);
const impact=[];
const mortgage={housing:3},move={moving:true,future:'US',moveDate:'2027-08'};
function diff(key,variant,base={}){
 const x={...ref,...base},y={...x,[key]:variant};
 function outcome(v){
  const p=build(v,date);if(!p.ready)return p.stop;
  const rows=m=>m?.pieces.map(z=>[z.id,z.broker,z.value,z.add]);
  return [rows(p.m),rows(p.future),p.h.down,p.h.payment,p.h.allocated,p.h.loan,project(v,p).paths[1].points];
 }
 assert.notDeepEqual(outcome(x),outcome(y),key);impact.push(key);
}
for(const [k,value] of Object.entries({country:'US',living:'FR',restricted:true,us:true,noETF:true,citizens:['BY'],destination:'FR',currency:'USD',capital:150000,expense:4500,housing:1,income:4,until:4,duration:1,draw:6500}))diff(k,value);
diff('net',3800,{monthly:undefined,net:4300});
diff('permit','none',{citizens:['RU']});
diff('moving',true,{...move,moving:false});diff('moveDate','2029-08',move);diff('future','LT',move);
diff('futurePermit','none',{...move,future:'LT',citizens:['RU']});
for(const [k,value] of Object.entries({houseCountry:'FR',price:270000,cost:8,net:4400,existing:1200,down:30,rate:8,term:15}))diff(k,value,mortgage);
for(const k of Object.keys(low)){
 let changed=false;
 for(let i=0;i<200&&!changed;i++){
  const v={...ref,until:i%31+1,duration:i%23};
  Object.keys(low).forEach((q,j)=>v[q]=(i*(j+1)+j)%(Math.max(high[q]??4,low[q])+1));
  const results=[low[k],high[k]??4].map(n=>allocate({...v,[k]:n}).stocks);
  if(results[0]!==results[1]){diff(k,high[k]??4,{...v,[k]:low[k]});changed=true}
 }
 assert(changed,k);
}
const stats={profiles:cases.length,loans,orders,impact};
write('results',{stats,cases});console.log('Scenarios',cases.length,loans,orders,impact.length);

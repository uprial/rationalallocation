'use strict';
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const {allocate,budget,defaultsFor,passports,cashFlow}=require('../../dist/logic.js');
const {build,project}=require('../../dist/portfolio.js');
const file=f=>fs.readFileSync(path.join(__dirname,'../../dist/',f),'utf8');
const when=new Date(2026,11,21);
const ref={...require('./support.cjs').base,country:'DE',citizens:['DE'],destination:'DE',currency:'EUR',income:0,capital:230000,expense:2000,net:4300,existing:0,housing:3,houseCountry:'DE',price:320000,down:20,cost:6.5,rate:5,term:25,until:20,duration:26,draw:2000,tolerance:4,reaction:2,experience:2,bond:2};
const plan=opts=>build({...ref,...opts},when);
const sum=(arr,key)=>arr.reduce((s,z)=>s+z[key],0);
const checks=[];
function test(name,fn){fn();checks.push(name)}
test('Фокус без фото и поиск страны вместо перебора списка',()=>{
 for(const name of ['index.html','app.js','style.css'])
  assert.doesNotMatch(file(name),/trakai|Тракай|photocredit|\.(?:jpg|jpeg|png|webp|avif)\b/i,name);
 assert(!fs.existsSync(path.join(__dirname,'../../dist/trakai.jpg')));
 const score=vm.runInNewContext(file('country.js')+'\ncountryScore');
 for(const [code,txt] of [['LT','Lietuva'],['LT','литв'],['RU','РФ'],['US','США'],['DE','герм'],['DE','deut'],['GB','uk'],['CZ','Česko'],['NZ','new zea']])assert(score({value:code,label:code},txt)>=0);
 assert.equal(score({value:'DE',label:'Germany'},'ZZZ'),-1);
});
test('Дубли гражданств и их порядок не дают лишних счетов',()=>{
 assert.deepEqual(passports({citizens:['LT','LT','RU','']}),['LT','RU']);
 assert.deepEqual(plan({citizens:['RU','LT','LT']}).m.accounts,plan({citizens:['LT','RU']}).m.accounts);
});
test('Один бюджет и один ипотечный платёж',()=>{
 assert.deepEqual(cashFlow(ref),{net:4300,expense:2000,balance:2300,surplus:2300,deficit:0});
 const {b,h,m}=plan({});
 assert.deepEqual([h.loan,h.payment,h.stressPay,h.fees,b.reserve,h.liquid,m.add],[212937,1245,1505,20800,6000,96137,1055]);
 assert.equal(sum(m.pieces,'add'),1055);
 const next=plan({existing:200});
 assert.equal(next.b.surplus,2300);assert.equal(next.h.cap,1305);assert.equal(next.m.add,2300-next.h.payment);
 assert.equal(plan({housing:0}).m.add,2300);
});
test('Смена страны и поправка собственных расходов на сделку',()=>{
 assert.deepEqual(['DE','LT','GB','CA','NZ','US','FR'].map(k=>defaultsFor(k)[1]),[6.5,1,3,2,1,3,7]);
 assert.equal(plan({cost:0}).h.fees,0);assert.equal(plan({cost:'1,5'}).h.fees,4800);
 assert.equal(plan({housing:2,price:150000}).h.monthly,2300);
});
test('Дефицит до даты снятий уменьшает капитал один раз',()=>{
 const v={...ref,net:1700,until:5,duration:5,housing:0,tolerance:0,draw:300},p=build(v);
 const sim=project(v,p);
 assert.equal(p.m.add,0);assert.equal(p.b.deficit,300);

 let balance=224000;
 const growth=(1+(p.r.stocks*.04+p.r.bonds*.01)/100)**(1/12);
 for(let i=1;i<=120;i++){
  balance=balance*growth-300;
  if(i%12===0)assert(Math.abs(sim.paths[1].points[i/12]-balance)<.00001);
 }
});
test('Год до цели не снижает долю акций',()=>{
 for(let i=0;i<60;i++)for(let j of [0,5,6,9,10,20,40]){
  const v={...ref,until:i,duration:j};
  assert(allocate(v).stocks<=allocate({...v,until:i+1}).stocks);
 }
});
test('Месячный взнос без стартовых покупок',()=>{
 const p=plan({housing:0,capital:6000});assert(!p.m.amount&&p.m.add===2300);
 for(const row of p.m.pieces)assert(!row.value&&row.add>0);
});
test('Отказ в счёте, смена валюты и площадки',()=>{
 const v={housing:0,capital:95000};
 assert(!plan({...v,restricted:true}).m);
 assert(!plan({...v,us:true}).m);
 assert(!plan({...v,living:'LT'}).m);
 assert(plan({...v,currency:'USD'}).m.pieces.some(x=>x.id==='VWRA'));
 const p=plan(v),z=p.m.accounts[0].rows[0];
 assert(!plan({...v,unavailable:[z.broker+'-'+z.id]}).m.pieces.some(y=>y.id===z.id&&y.broker===z.broker));
});
console.log('Budget, loans, aliases, switches and duplicates',checks.length);

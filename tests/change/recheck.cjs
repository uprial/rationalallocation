'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {build,project}=require('../../dist/portfolio.js'),{housing}=require('../../dist/logic.js');
const {listings,refs}=require('../../dist/catalog.js'),{sources}=require('../fixtures/originals.json');
const today=new Date(2026,11,21);
const ref={...require('./support.cjs').base,country:'DE',citizens:['DE'],destination:'DE',currency:'EUR',income:0,capital:230000,expense:2000,net:4300,existing:0,housing:0,houseCountry:'DE',price:100000,down:20,cost:0,rate:5,term:25,until:20,duration:26,draw:2000,tolerance:4,reaction:2,experience:2,bond:2};
const moving={moving:true,future:'US',moveDate:'2027-12',destination:'US',currency:'USD'};
const calc=options=>build({...ref,...options},today);
const checks=[],failed=[];
function test(code,label,fn){
 try{fn();checks.push({code,label})}catch(e){failed.push([code,label,e.message]);console.error(code,label,e.message.slice(0,170))}
}

test('R01','Расходы в Швейцарии без IB',()=>{
 const p=calc({citizens:['BY'],currency:'CHF',destination:'CH'});
 assert(p.m.accounts.every(a=>a.key==='T212'));
 assert(p.m.pieces.some(x=>x.id==='XSMI'));
});
test('R02','Достаточно денег впритык при комиссии 1,1%',()=>{
 const h=housing({...ref,housing:2,capital:107100,cost:'1,1'});
 assert.deepEqual([h.fees,h.cashMax,h.allocated,h.gap],[1100,100000,101100,0]);
});
test('R03','Точный первый взнос 16,4% без лишнего евро',()=>{
 const h=housing({...ref,housing:3,capital:22400,down:'16.4'});
 assert.deepEqual([h.down,h.loan,h.gap,h.max],[16400,83600,0,100000]);
});

test('R04','Реестр и карточка инструмента различаются',()=>{
 for(const a of calc({until:0,duration:46}).m.accounts)for(const r of a.rows){
  assert.notEqual(a.protection.registry,r.url);assert.notEqual(a.protection.source,r.url);
 }
});
test('R05','После переезда срок до разового снятия сокращается',()=>{
 const p=calc({...moving,until:7,duration:0,moveDate:'2032-12'});
 assert(p.future.pieces.some(x=>x.id==='SGOV')&&p.m.pieces.some(x=>x.id==='AGGU'));
});
test('R06','Переезд после окончания плана не меняет покупки до цели',()=>{
 const opts={...moving,moveDate:'2034-01',until:6,duration:0};
 assert.equal(calc(opts).future,null);
 assert.deepEqual(calc(opts).m.blocks,calc({...opts,moving:false}).m.blocks);
});

test('R07','Оба периода подчиняются ограничениям по паспортам',()=>{
 const p=calc({...moving,citizens:['BY']});
 assert(p.future&&[p.m,p.future].every(m=>!m.accounts.some(a=>a.key==='IB')));
 assert(!calc({...moving,citizens:['BY'],permit:'none'}).m);
});
test('R08','Жильё и резерв не финансируют снятия',()=>{
 const v={...ref,until:0,duration:30,housing:2},p=build(v);
 assert.equal(project(v,p).principal,124000);
});
test('R09','Изменение только числа брокеров не меняет сумму актива',()=>{
 for(let capital=130000;capital<130100;capital++){
  const totals=m=>Object.fromEntries(m.blocks.map(z=>[z.id,z.value]));
  const two=calc({capital}).m,one=calc({capital,exclusions:['T212']}).m;
  assert.equal(two.accounts.length,2);assert.equal(one.accounts.length,1);
  assert.deepEqual(totals(two),totals(one),String(capital));
 }
});
test('R10','В момент переезда график показывает новый портфель',()=>{
 const opts={...ref,...moving,destination:'FR'},s=project(opts,build(opts,today));
 assert.deepEqual(s.weightsAt(11),s.initial);
 assert.deepEqual(s.weightsAt(12),s.later);
 assert.notDeepEqual(s.initial,s.later);
});
test('R11','Рассрочка без процентов на 25 лет',()=>{
 const h=housing({...ref,housing:3,price:41625,down:20,term:25,rate:0});
 assert.deepEqual([h.loan,h.payment,h.monthly],[33300,111,2189]);
});
if(process.env.QA_OUT)fs.writeFileSync(path.join(process.env.QA_OUT,'recheck.json'),JSON.stringify({checks,failed},null,2));
console.log('Повторная проверка',checks.length,'успешно,',failed.length,'ошибок');
assert.equal(failed.length,0,failed.map(f=>f[0]).join(', '));

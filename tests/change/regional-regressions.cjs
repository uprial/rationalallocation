'use strict';
const fs=require('node:fs'),vm=require('node:vm'),path=require('node:path'),assert=require('node:assert/strict');
const {build,project,markets}=require('../../dist/portfolio'),{refs,listings}=require('../../dist/catalog');
const read=(file,s,ctx={})=>vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../../dist/'+file+'.js'),'utf8')+'\n'+s,ctx);
const base={...require('./support.cjs').base,country:'AE',destination:'AE',currency:'AED',income:0,net:3000,expense:1000,capital:95000,until:20,duration:25,draw:1000,tolerance:4,reaction:2,experience:2,bond:2,housing:0,citizens:['RU']};
const cases=[],calc=extra=>build({...base,...extra});
function test(id,label,fn){
 try{cases.push({id,label,n:fn()})}catch(e){cases.push({id,label,error:e.message.slice(0,200)})}
}

test('R26','План без счёта не возвращает портфель',()=>{
 for(const country of ['KZ','RU','BY','GB','NZ','CA']){
  const p=calc({country,citizens:['RU'],exclusions:country==='NZ'?['STK']:[]});assert(!p.m&&!p.ready&&p.stop);
 }return 6;
});
test('R27','Расходы в дирхамах',()=>{
 assert.equal(read('geography','units').AE,'AED');
 for(const currency of ['EUR','AED','USD']){
  const p=calc({currency,citizens:['RU']});
  assert.equal(p.m.add,2000);assert.equal(p.m.amount,92000);
 }return 3;
});
test('R28','Поиск ОАЭ по аббревиатуре и названию страны',()=>{
 const score=read('country','countryScore'),codes=read('content','regions');
 for(const q of ['ОАЭ','АОЭ','UAE','Эмираты','Dubai','Дубай','United Arab Emirates','AE']){
  const names=new Intl.DisplayNames('ru',{type:'region'});
  const matches=codes.map(c=>[c,score({value:c,label:names.of(c)},q)]).filter(x=>x[1]>=0).sort((a,b)=>a[1]-b[1]);
  assert.equal(matches[0]?.[0],'AE',q);
 }
 return 8;
});

test('R29','Доступность ETF опирается на конкретного брокера и его условия',()=>{
 const p=calc({citizens:['BY']});
 const rows=p.m.accounts[0].rows;
 assert(rows.every(z=>z.broker==='EXP'&&z.url&&z.terms.includes('etf-trading')));return rows.length;
});
test('R30','Суммы при переезде в ОАЭ',()=>{
 const v={...base,country:'LT',citizens:['RU'],moving:true,future:'AE',moveDate:'2027-12'};
 const p=build(v,new Date(2026,11,22)),s=project(v,p);
 assert.equal(Math.round(s.paths[1].atMove),p.future.amount);
 assert.equal(p.future.add,2000);return 1;
});
test('R31','Отказ по листингу исключает его из результата',()=>{
 const p=calc({citizens:['BY'],unavailable:['EXP-VT']});
 if(p.ready)assert(!p.m.pieces.some(z=>z.id==='VT'));else assert(p.stop==='equity');
 return 1;
});
assert(!cases.some(x=>x.error),JSON.stringify(cases));assert.equal(cases.length,6);
console.log('R26–31',cases.length);

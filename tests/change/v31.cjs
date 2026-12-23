'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const src=fs.readFileSync(path.resolve(__dirname,'../../src/ui/plan-view.js'),'utf8');
assert(!/22 декабря 2026|December 22, 2026|декабрь 2026 года/.test(src),'Use reference dates from the catalogue');
assert(src.includes('expensesBook.usClose.asOf')&&src.includes('expensesBook.fx.period'));
assert(src.includes('accountTariff(acct.key,c).custody==null'));

const vm=require('node:vm');
const summary=src.slice(src.indexOf('function netSummary('),src.indexOf('function renderNetPlan('));
const render=(custody,moved=false)=>{
 const sim={paths:[null,{first:{},costs:{}}],years:15,spendingYears:30,
  frames:[0,1].map((i)=>({month:12*i,m:{accounts:[{key:'EXP'}],access:{residence:i?'HK':'FR'}},
   prices:{},weights:i?[55,25,20,0]:[20,60,20,0]}))};
 return vm.runInNewContext(summary+'\nnetSummary(sim)',{sim,t:ru=>ru,chartValue:x=>x,markets:{EXP:{name:'Schwab'}},
  resultPlan:{future:moved},countryName:x=>x,a:{country:'FR',future:'HK',currency:'USD',moveDate:'2030-10'},
  expensesBook:{date:'2027-01-05',fx:{period:'2027-01'}},
  accountTariff:(_,country)=>({custody:country==='HK'?custody:0})});
};
const example=render(null,true);
const note=example.notes.join(' ');
assert(note.includes('Schwab (HK)')&&!note.includes('Schwab (FR)'));
assert(note.includes('FR на HK')&&note.includes('2030-10')&&note.includes('Личные налоги'));
assert(note.includes('2027-01-05')&&note.includes('2027-01'));
assert.equal(example.schedule.length,2,'A local/global shift changes the schedule too');
assert.equal(example.costsRows.at(-1)[0],'Всего по известным тарифам');
for(const rate of [0,{pct:.01}])assert(!render(rate).notes.join(' ').includes('неизвестна'));

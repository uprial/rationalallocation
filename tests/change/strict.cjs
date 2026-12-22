'use strict';
const assert=require('node:assert/strict'),fs=require('fs'),path=require('path');
const {build}=require('../../dist/portfolio'),{allocate}=require('../../dist/logic');
const base={country:'LT',destination:'LT',currency:'EUR',citizens:['BY'],permit:'temporary',net:3000,expense:1000,capital:95000,until:20,duration:25,draw:1000,income:0,holding:4,experience:2,bond:2,range:1,flight:1,tip:1,reaction:2,smooth:1,knowledge:2,appetite:1,owned:2,stock25:2,band:2,housing:0};
const calc=patch=>build({...base,...patch});
const tests={
 R32(){const m=calc({country:'US',citizens:['US'],currency:'USD',destination:'US',noETF:true}).m;assert(m.accounts.length);assert(m.pieces.filter(z=>z.broker).every(z=>z.fund.type==='mutual'))},
 R33(){for(const v of [{country:'KZ'},{permit:'none'},{country:'BY'},{restricted:true},{citizens:['BY','US']},{exclusions:['SWED','SEB','T212','IB']}]){const p=calc(v);assert(p.stop&&!p.ready&&!p.m)}},
 R34(){
  const banned=new RegExp(fs.readFileSync(path.join(__dirname,'../fixtures/no-delegation.txt'),'utf8').trim(),'iu');
  for(const sample of ['Уточните у брокера','проверьте, доступен ли фонд','запросите доступ','please verify this ETF','Contact the broker','Check account coverage','подтвердить доступность самостоятельно'])assert(banned.test(sample));
  for(const f of ['plan-view','export','app','content','country']){
   const s=fs.readFileSync(path.join(__dirname,'../../dist/'+f+'.js'),'utf8')
    .replace(/shield-check|class="check"|check\(/g,'');
   const m=banned.exec(s);assert(!m,f+' contains a self-check instruction '+m?.[0]);
  }
 },
 R35(){for(const p of [calc({}),calc({country:'DE',citizens:['DE']}),calc({country:'US',citizens:['US']})]){
  assert(p.ready&&p.m.accounts.length);for(const r of p.m.accounts)assert(r.protection?.registry&&r.protection?.scheme);
  for(const z of p.m.pieces)if(z.kind!=='cash')assert(z.broker&&z.url&&!['enquiry','market','quote','model'].includes(z.proof))
 }},
 R36(){const z=allocate(base);assert(z.vanguard&&z.schwab);for(const [i,k] of ['stocks','bonds','cash'].entries())assert.equal(z[k],(z.vanguard[i]+z.schwab[i])/2)},
 R37(){const p=calc({moving:true,future:'BY',moveDate:'2028-07'});assert(p.stop&&!p.ready&&!p.m)},
 R38(){assert(calc({capital:0,net:1000}).stop);assert(calc({country:'LT',noETF:true,until:20}).m?.accounts.some(a=>a.key==='SWED'))}
};
let failures=0;
for(const [id,test] of Object.entries(tests))try{test();console.log(id,'ok')}catch(e){failures++;console.error(id,e.message.slice(0,148))}
assert.equal(failures,0);
module.exports={base};

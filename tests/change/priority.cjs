'use strict';
// A separate non-optional release gate, with expectations independent of the broker router.
const assert=require('node:assert/strict'),fs=require('node:fs');
const {build,project,markets,accessFor}=require('./plans.cjs');
const {accountOptions,overlaps}=require('../../dist/accounts.js');
const {listings}=require('../../dist/catalog.js');
const {euStates}=require('../../dist/logic.js');
const out=process.env.QA_OUT,tests={},failed=[],focus=[];
function test(name,fn){try{const n=fn();tests[name]=n;console.log(name,n)}catch(e){failed.push([name,e.message.slice(0,200)]);console.error(name,e.stack.slice(0,285))}}
function save(name,data){if(out)fs.writeFileSync(out+'/'+name+'.json',JSON.stringify(data,null,1))}
const profile=require('./support.cjs').legacyProfile('LT','RU');
const calc=(patch={})=>build({...profile,...patch},new Date(2026,11,22));
const sum=(a,k)=>a.reduce((s,z)=>s+z[k],0);
const names=m=>m.accounts.map(a=>a.key);
const matrix={LT:{RU:['IB','LY','T212'],BY:['T212','LY']},PL:{RU:['T212','IB'],BY:['T212']},CY:{RU:['T212','IB'],BY:['T212']}};
for(const [country,ports] of Object.entries(matrix))for(const [id,brokers] of Object.entries(ports)){
 test('FOCUS '+country+' / '+id,()=>{
  let n=0;
  for(const [citizens,permit,status] of [[[id],'','unknown'],[[id],'temporary','temporary'],[[id],'permanent','permanent'],[[id],'none','none'],[[id,country],'none','citizen'],[[country,id],'','citizen'],[[id,'DE'],'temporary','citizen'],[[id,'KZ'],'permanent','permanent']]){
   for(const capital of [3000,95000,520000])for(const mode of ['base','high','short','home','bonds']){
    const v={...profile,country,destination:country,citizens,permit,capital,currency:country==='PL'?'PLN':'EUR'};
    if(mode==='high')Object.assign(v,require('./support.cjs').high);
    if(mode==='short')Object.assign(v,{until:4,duration:0});
    if(mode==='home')v.housing=1;
    if(mode==='bonds')Object.assign(v,require('./support.cjs').low);

    const p=build(v);
    const ok=!['unknown','none'].includes(status);
    require('./support.cjs').audit(v,p,ok);
    if(ok){
     assert(p.m.accounts.every(a=>brokers.includes(a.key)));
     // The only short bond is at IB. Adding T212 to its custody group
     // would increase the already binding 50% exposure.
     const binding=country==='LT'&&id==='RU'&&mode==='short';
     if(binding&&p.m.target>=3){assert.equal(p.m.blocked.broker,50);assert(!p.m.shared)}
     assert.equal(p.m.accounts.length,Math.min(p.m.target,binding?2:brokers.length));
     assert(!p.m.pieces.some(z=>z.fund?.type==='mutual'));
    }else assert.equal(p.stop,'permit');
    focus.push([country,id,status,mode,capital,p.stop||names(p.m)]);n++;
   }
  }
  return n;
 });
}
assert.equal(focus.length,720);
save('focus',focus);
const calcHome=opts=>{
 const v={...profile,...opts},core=require('../../dist/logic');
 return {h:core.housing(v),b:core.budget(v)};
};
test('33 home equity / net wealth',()=>{
 let n=0;
 for(const housing of [2,3])for(const capital of [40000,160000,460000])for(const price of [0,80000,200000,800000])for(const cost of [0,1.2,6.5])for(const debt of [0,17000])for(const down of [20,30,100]){
  const {h,b}=calcHome({housing,capital:capital-debt,price,cost,down,houseCountry:'LT',rate:4,term:20});
  if(!price||h.gap){assert.equal(h.equityShare,null);n++;continue}
  const net=capital-debt-Math.ceil(price*cost/100);
  assert.equal(h.netAssets,net);assert.equal(h.equity,price-h.loan);
  assert.equal(h.equity+h.liquid+b.reserve,net);
  assert(Math.abs(h.equityShare-100*h.equity/net)<1e-8);
  assert(h.equityShare>=0&&h.equityShare<=100);n++;
 }
 const h=calcHome({housing:3,houseCountry:'LT',price:100000,down:20,rate:4,term:25,cost:2,capital:102000}).h;
 assert.deepEqual([h.equity,h.netAssets,h.equityShare],[20000,100000,20]);
 return n+1;
});

assert.equal(failed.length,0);save('priority',tests);

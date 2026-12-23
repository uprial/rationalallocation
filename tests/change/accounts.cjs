'use strict';
const assert=require('node:assert/strict');
const {profile,write,codes,audit,supported,date}=require('./support.cjs');
const {accessFor,build,register}=require('./plans.cjs');
const src=require('../fixtures/ir-source.json');
const stats={pairs:0,plans:0,stops:{},byEntity:{},exclusions:0};
const ids=Object.keys(register.entities);
assert.equal(codes.length,249);
assert.deepEqual(ids.sort(),['DW','FID','HAPI','HL','IBIE','IBUS','IEG','ING','LY','SCH','SWED','TCY','TD','TDE','TUK','VBS','VF','XTBPL']);
for(const c of codes)for(const id of codes){
 const v=profile(c,id),a=accessFor(v),ok=supported(v);
 stats.pairs++;
 assert.equal(!a.reason,ok,[c,id,a.reason].join('/'));
 if(!ok){stats.stops[a.reason]=(stats.stops[a.reason]||0)+1;continue}
 if(id==='BY')assert(!a.candidates.includes('IB'));
 if(c==='US')assert.deepEqual(a.candidates,['FID','SCH',...(id==='BY'?[]:['IB']),...(id==='US'?['VBS']:[])]);
 const p=build(v,date);audit(v,p,true);stats.plans++;
 for(const key of a.candidates){
  const entity=register.entity(key,c);
  assert(entity?.code&&entity.source.startsWith('https://'));
  const k=ids.find(i=>register.entities[i]===entity);assert(k);
  stats.byEntity[k]=(stats.byEntity[k]||0)+1;
 }
}
assert.equal(stats.pairs,62001);
assert.equal(Object.keys(stats.byEntity).length,18);
for(const [country,keys] of [['LT',['SWED','IB','T212','LY']],['DE',['IB','ING','T212']]])for(const id of ['BY','RU','FR','DE'])for(let mask=0;mask<2**keys.length;mask++){
 const exclusions=keys.filter((k,i)=>mask&(1<<i));
 const v=profile(country,id,{exclusions}),a=accessFor(v);
 const allowed=keys.filter(k=>!(id==='BY'&&k==='IB')&&!exclusions.includes(k));
 assert.deepEqual(a.candidates,allowed);
 assert.deepEqual(a.book.priorities.slice(3),src.priority[country].slice(3));
 assert.deepEqual(a.book.banks.map(b=>b[0]),country==='LT'?['Swedbank','Luminor']:['Comdirect','ING']);
 assert.equal(a.book.contacts.includes('IB IE'),id!=='BY');
 const p=build(v,date);audit(v,p,!!allowed.length);stats.exclusions++;
}
for(const c of ['CH','AE','QA']){
 assert.deepEqual(accessFor(profile(c,'RU')).candidates,['EXP','IB']);
 assert.deepEqual(accessFor(profile(c,'BY')).candidates,['EXP']);
}
assert.deepEqual(accessFor(profile('NZ','RU')).candidates,['STK','IB']);
assert.deepEqual(accessFor(profile('AU','BY')).candidates,['EXP','STK']);
write('accounts',stats);console.log('Account rules',stats.pairs,stats.plans,stats.exclusions);

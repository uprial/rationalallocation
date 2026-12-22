'use strict';
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {unavailableEtfs,write}=require('./support.cjs');
const full=require(path.resolve(process.argv[2],'portfolio')),slim=require('../../dist/portfolio');
const data=require('node:zlib').gunzipSync(fs.readFileSync(path.join(__dirname,'../fixtures/cohort-v22.jsonl.gz')));
assert.equal(require('node:crypto').createHash('sha256').update(data).digest('hex'),'9d51b4820a99218d0c93b7a5da46365baaa92643d033dbc0cabd428e6b97d497');
function snapshot(mod,v,date){
 const plan=mod.build(v,date);
 // Internal search aliases include archived firms. Keep every monetary value, row, bank and URL.
 for(const x of [plan.today,plan.m?.access,plan.future?.access].filter(Boolean))delete x.book.aliases;
 return plan;
}
const stats={profiles:0,ready:0,stopped:0,conflicts:0,formReady:0};
for(const line of data.toString().trim().split('\n')){
 const [v,dt]=JSON.parse(line),date=dt?new Date(dt):new Date(2026,11,22);

 if(v.noETF)v.unavailable=[...new Set([...(v.unavailable||[]),...unavailableEtfs])];
 delete v.noETF;delete v.multiTax;
 // R96. Legacy inputs sometimes declare two incompatible monthly surpluses.
 // Only income and expenses are visible. A stale imported field must not change the result.
 const conflict=v.monthly!=null&&v.monthly!==v.net-v.expense;
 if(conflict){
  const submitted={...v};delete submitted.monthly;
  const form=snapshot(full,submitted,date);
  assert.deepStrictEqual(snapshot(slim,v,date),form,'Stale surplus at row '+(stats.profiles+1));
  stats.conflicts++;
  if(form.ready)stats.formReady++;
 }
 // Separately retain the historical stress case based on the stated surplus.
 if(v.monthly!=null)v.net=Number(v.expense||0)+Number(v.monthly);
 delete v.monthly;
 const a=snapshot(full,v,date),b=snapshot(slim,v,date);
 try{assert.deepStrictEqual(b,a)}catch(e){console.error('Cohort row',stats.profiles+1,line);throw e}
 if(!conflict&&a.ready)stats.formReady++;
 stats.profiles++;
 if(a.ready){stats.ready++;assert(!a.b.missing&&!a.h.gap)}else stats.stopped++;
}
assert.equal(stats.profiles,147209);
assert.equal(stats.conflicts,9284);
console.log('Full and public catalogues agree',stats);write('pruning',stats);

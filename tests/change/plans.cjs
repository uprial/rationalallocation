'use strict';
// Only shared synthetic cases live here. Browser runs and original providers are independent.
const assert=require('node:assert/strict');
const engine=require('../../dist/portfolio');
const keys=new Set(),cases=new Map(),shared=new Map();
const {createHash}=require('node:crypto');
let suite='standalone';
const perSuite=new Set();
function identity(v,date){
 // Inputs are flat except for ordered arrays. Preserve passport and exclusion order.
 return JSON.stringify([Object.keys(v).sort().map(k=>[k,v[k],v[k]===undefined]),date]);
}
const digest=key=>createHash('sha256').update(key).digest('hex');
function run(name){
 suite=name;
 require('./'+name+'.cjs');
 // Large independent sweeps need no cached objects after their own assertions.
 if(!['international','audit16','ru-by','regions','alternatives'].includes(name)){
  for(const key of perSuite.keys())cases.delete(key);
 }
 perSuite.clear();
}
function build(v,date){
 const key=identity(v,date),prior=cases.get(key);
 if(prior){
  const pair=prior.owner+' / '+suite;
  shared.set(pair,(shared.get(pair)||0)+1);
  return prior.plan;
 }
 const id=digest(key);
 assert(!keys.has(id),'Repeated uncached scenario in '+suite+' '+id);
 keys.add(id);
 const plan=engine.build(v,date);
 // Only retain cases with more assertions in this or another suite.
 if(!['attribution','stress','precision','coverage'].includes(suite)){
  cases.set(key,{owner:suite,plan});perSuite.add(key);
 }
 return plan;
}
function unique(set,v,date){
 const key=identity(v,date);
 if(set.has(key))return false;
 set.add(key);return true;
}
function report(){
 // These test groups deliberately use the same result for different assertions.
 const sharing={audit16:3,eligibility:2,selection:7,recheck:1,regression:28,exposure:2};
 for(const [pair,count] of shared){
  const [a,b]=pair.split(' / ');
  if(a===b)assert(count<=(sharing[a]||0),'Duplicate test input '+pair+' '+count);
 }
 const path=require('node:path');
 const suites=Object.keys(require.cache).filter(file=>path.dirname(file)===__dirname).map(file=>path.basename(file));
 const stats={suites,calculated:keys.size,reused:[...shared.values()].reduce((n,k)=>n+k,0),bySuite:Object.fromEntries(shared)};
 console.log('Shared inputs',stats);
 require('./support.cjs').write('shared-inputs',stats);
 return stats;
}
module.exports={...engine,build,unique,run,report};

'use strict';
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm'),assert=require('node:assert/strict');
const site=path.resolve(__dirname,'../../dist');
if(process.env.QA_OUT)fs.mkdirSync(process.env.QA_OUT,{recursive:true});
const html=fs.readFileSync(path.join(site,'index.html'),'utf8');
const scripts=Array.from(html.matchAll(/<script src="([^"]+)"/g),x=>x[1]);
assert(scripts.indexOf('accounts.js')>=0&&scripts.indexOf('accounts.js')<scripts.indexOf('portfolio.js'));
for(const file of scripts)new vm.Script(fs.readFileSync(path.join(site,file),'utf8'),{filename:file});
// A mobile viewport can resize between the deferred view script and app.js.
const early=vm.createContext({document:{getElementById:()=>null},window:{addEventListener:(event,handler)=>{if(event==='resize')handler()}}});
for(const file of scripts.slice(0,scripts.indexOf('app.js')))vm.runInContext(fs.readFileSync(path.join(site,file),'utf8'),early,{filename:file});
// R75. Global browser scripts share a scope, unlike separate CommonJS modules.
assert.equal(vm.runInContext("defaultRate('DE','EUR')",early),require('../../data/housing/rates.json').ECB.markets.DE[1]);
assert.equal(vm.runInContext('rateFor([.1,.2],[80,20])',early),.12);
require('./v31.cjs');
const plans=require('./plans.cjs');
for(const file of ['integrity','implementation','policy','active','international','world','belgium','goals','housing','audit16','stress','averaging','eligibility','ru-by','coverage','regions','regional-regressions','priority','selection','attribution','rial','alternatives','recheck','precision','access-regressions','bugs','regression','compare','accounts','exposure'])plans.run(file);
const stats=plans.report();
assert(stats.calculated>=147209,'Lost existing distinct calculation coverage');
// Independent repeatability control, deliberately outside the pool.
const {profile,date}=require('./support.cjs'),{build}=require('../../dist/portfolio');
const sample=profile('LT','RU'),first=build(sample,date);
assert.deepEqual(first,build(structuredClone(sample),date));
console.log('All logic checks passed');

'use strict';
// Deliberately separate reference model for the substitution ranking. Never import
// the production alternative list. Compare index/FX characteristics, not prices.
const {build,markets}=require('./plans.cjs');
const assert=require('node:assert/strict'),fs=require('node:fs');
const spec={
 VWCE:['all','FTSE','EUR','X'],VWCE_AS:['all','FTSE','EUR','A'],VWRA:['all','FTSE','USD','L'],VWRP:['all','FTSE','GBP','L'],
 FWRA:['invesco','FTSE','EUR','M'],SPYI:['spdr','ACWI-IMI','EUR','X'],
 EUNA:['agg','Global Aggregate','EUR','X'],AGGH:['agg','Global Aggregate','EUR','A'],VAGF:['vag','Global Aggregate Float Adjusted','EUR','X']
};
const universe=[['VWCE','VWCE_AS','VWRA','VWRP','FWRA','SPYI'],['EUNA','AGGH','VAGF']];
const {profile,audit,write}=require('./support.cjs');
const routes={IB:'XALM',SWED:'',T212:'XLM'};
const log={cases:0,original:0,isin:0,benchmark:0,segment:0,stopped:0,mutual:0,grouped:0};
for(const [country,citizen,allowed] of [['LT','RU',['SWED','IB','T212']],['LT','BY',['SWED','T212']],['LT','RU',['SWED']],['PL','BY',['T212']],['CY','RU',['IB']],['BE','BY',[]],['CY','RU',['T212','IB']]]){
 for(const allowedIds of universe)for(let mask=0;mask<(allowed.length?2**allowedIds.length:1);mask++)for(const partial of (allowed.length>1&&mask?[false,true]:[false])){
  const rejected=[];
  for(const k of allowed)allowedIds.forEach((id,i)=>{if((mask>>i)&1&&(!partial||k===allowed[0]))rejected.push(k+'-'+id)});

  const v=profile(country,citizen,{destination:'LT',currency:'EUR',net:2750,expense:750,capital:102250,until:25,exclusions:Object.keys(markets).filter(k=>!allowed.includes(k)),unavailable:rejected});
  const p=build(v);audit(v,p);
  const stock=allowedIds.includes('VWCE'),weight=stock?80:17.5;
  const primary=allowedIds[0];
  const distance=id=>{
   const [fund,index,fx]=spec[id],[pf,pi,px]=spec[primary];
   if(id===primary)return 0;
   if(fund===pf)return fx===px?1:2;
   return index===pi?3:4;
  };
  const eligible=id=>allowed.filter(k=>routes[k].includes(spec[id][3])&&!rejected.includes(k+'-'+id));
  const options=allowedIds.filter(id=>eligible(id).length);

  log.cases++;
  if(!p.ready){
   assert(!options.length&&!allowed.includes('SWED'));log.stopped++;continue;
  }
  const m=p.m;
  const b=m.blocks.find(b=>options.includes(b.id));
  const split=!stock&&m.blocks.some(z=>z.anchor)&&b;
  const expected=split?8.5:weight;
  if(options.length){
   assert(b&&b.weight===expected&&b.value===expected*1000&&b.add===expected*20);
   const best=Math.min(...options.map(distance));
   assert.equal(distance(b.id),best,country+citizen+' '+mask+' '+b.id);
   assert.deepEqual(b.options,eligible(b.id));
   log[['original','isin','isin','benchmark','segment'][best]]++;
  }else{
   const parts=m.blocks.filter(z=>z.kind===(stock?'world':'bonds'));
   if(parts.every(z=>z.fund.type==='mutual'))log.mutual++;
   else if(!stock){assert(parts.every(z=>z.anchor));log.grouped++}
   else{assert.deepEqual(parts.map(z=>z.id),['VUAA','EXUS','IS3N']);log.grouped++}
  }
 }
}
// Independence is never inferred simply from a count of brands.
for(const country of ['AT','FR','ES','NL','IT','LT','DE','CY','PL','GB'])for(const p of ['BY','RU','UA'])for(const capital of [95000,170000,420000]){

 const v=profile(country,p,{capital}),plan=build(v);audit(v,plan,true);
 const m=plan.m;
 const keys=m.accounts.map(a=>a.key);
 const shared=keys.includes('T212')&&keys.includes('IB');
 const overlap=m.accounts.filter(a=>shared&&['T212','IB'].includes(a.key)).reduce((s,a)=>s+a.weight,0);
 assert.equal(m.custody.commonWeight,overlap);assert.equal(m.shared,shared);
 if(shared)assert(!m.available.some(k=>!keys.includes(k)&&m.blocks.every(b=>b.options.includes(k))),country+' alternate');
 assert.equal(m.custody.independent,null);
}
console.log('5. Minimum substitution distance',log,'14. Custody scenarios',90);
if(process.env.QA_OUT)fs.writeFileSync(process.env.QA_OUT+'/selection.json',JSON.stringify(log,null,1));

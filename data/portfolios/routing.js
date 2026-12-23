// Region counts refer to different accounts. Home can already be Europe or the US.
function strategy(v,r,amount,expense){
 const years=expense?amount/(12*expense):null;
 const local=v.destination&&v.destination!=='MULTI'?brokerRegion(v.destination):null;
 const zones=[...new Set(['US','Europe',local].filter(Boolean))];
 const near=core.num(v.duration)>=30&&core.num(v.until)<5;
 const constrained=core.passports(v).some(k=>k==='RU'||k==='BY')&&
   ['temporary','permanent'].includes(v.permit)&&eea14.includes(v.country)&&
   !core.passports(v).some(k=>core.euStates.includes(k));
 const advance=near||constrained?1:0;
 const levels=years===null?1:Math.min(6,1+Math.floor(years/5)+advance);
 const slots=[local,'US','Europe','US','Europe',local].slice(0,levels);
 const wanted={};
 slots.forEach((zone,i)=>{if(zone)wanted[zone]=Math.max(wanted[zone]||0,i<3?1:2)});
 const target=r.type!=='mix'||r.cash===100?0:Math.max(1,Object.values(wanted).reduce((a,b)=>a+b,0));
 return {years,target,zones,wanted,near,constrained};
}
// Net equity at a particular anniversary. A pre-existing mortgage is already in spending.
function homeAt(v,h,month){
 if(!h.active)return 0;
 const owed=h.owned?h.outstanding:h.loan;
 if(!owed||!month)return h.equity||0;
 const months=(h.owned?core.num(v.oldTerm):h.term)*12;
 if(!months)return h.equity;
 const rate=(h.owned?core.num(v.oldRate):h.rate)/1200;
 const left=Math.max(0,months-month);
 const outstanding=owed*(rate?Math.expm1(-left*Math.log1p(rate))/Math.expm1(-months*Math.log1p(rate)):left/months);
 return h.price-outstanding;
}
function withHome(v,b,h,month=0){
 return {...v,home:h.localHome,property:homeAt(v,h,month),propertyCountry:h.c,reserve:b.reserve};
}
function stockBudget(v,amount,add){
 const liquid=amount||add;
 const home=v.home?Math.max(0,v.property||0):0;
 const total=Math.max(0,liquid+(v.reserve||0)+(v.property||0));
 // The first payment is part of wealth. The reserve never funds an order.
 const goal=.20*total;
 return {total,goal,home,excess:Math.max(0,home-goal),
  desired:liquid&&!(v.home&&!v.propertyCountry)?Math.max(0,Math.round(200*(v.remainingLocal??(goal-home))/liquid)/2):0};
}
function limitFor(t,currency){
 const limits={'KDPW':[20100,'EUR',.9],'SIPC':[500000,'USD',1],'FSCS':[85000,'GBP',1],'ICS / ICCL':[20000,'EUR',.9],
  'EdB':[20000,'EUR',.9],'EdW':[20000,'EUR',.9],'ICF':[20000,'EUR',.9],
  'IID':[22000,'EUR',1],'Tagatisfond':[20000,'EUR',1],'CIPF':[1000000,'CAD',1]};
 const row=limits[t.scheme],fx=expensesBook.fx.rates;
 return row?{cap:row[0],unit:row[1],fraction:row[2],amount:row[0]*fx[currency]/fx[row[1]]}:null;
}
function selectCustodians(v,access,blocks,keys,strat,amount){
 const req=blocks.filter(b=>b.options.length),n=keys.length,primary=access.book.primary;
 const seat=k=>register.entity(k,access.residence).seat;
 const future=v.moving&&v.future&&v.future!==access.residence?nextResidence(v):null;
 const post=future?accessFor(future):null;
 const usable=k=>post&&!post.reason?req.filter(b=>offer(future,post,k,b.id)).reduce((s,b)=>s+b.weight,0):0;
 const weight=k=>req.reduce((s,b)=>s+(b.options.includes(k)?b.weight:0),0);
 const portable=Object.fromEntries(keys.map(k=>[k,usable(k)]));
 const limit=k=>limitFor(register.entity(k,access.residence),v.currency);
 let best,bestScore;
 const earlier=(a,b)=>{for(let i=0;i<a.length;i++){if(a[i]!==b[i])return a[i]<b[i]}return false};
 for(let size=Math.min(n,strat.target);size<=n&&!best;size++){
  for(let mask=1;mask<(1<<n);mask++){
   const group=keys.filter((k,i)=>mask&(1<<i));
   if(group.length!==size||req.some(b=>!group.some(k=>b.options.includes(k))))continue;
   const missing=Object.entries(strat.wanted).reduce((s,[z,q])=>s+Math.max(0,q-group.filter(k=>brokerRegion(seat(k))===z).length),0);
   const uncovered=group.reduce((sum,k)=>{
    const l=limit(k),x=amount/size;
    return sum+(l?Math.max(0,x-l.amount,(x-(l.cap===20100?l.amount*3000/20100:0))*(1-l.fraction)):x);
   },0);
   const score=[...primary.map(k=>Number(!group.includes(k))),missing,Number(directory.overlaps(group)),
    -new Set(group.map(seat)).size,-group.reduce((s,k)=>s+portable[k],0),
    -group.reduce((s,k)=>s+weight(k),0),uncovered,group.includes('HL')?1:0];
   if(!best||earlier(score,bestScore)){best=group;bestScore=score}
  }
 }
 return brokerOrder(access,req,best||[]);
}
function blockRisk(accounts,custody){
 const seats={};
 for(const a of accounts)seats[a.protection.seat]=(seats[a.protection.seat]||0)+a.weight;
 return {broker:Math.max(0,...accounts.map(a=>a.weight)),jurisdiction:Math.max(0,...Object.values(seats)),
  common:Math.max(0,...custody.risks.map(pair=>accounts.filter(a=>pair.includes(a.key)).reduce((s,a)=>s+a.weight,0)))};
}

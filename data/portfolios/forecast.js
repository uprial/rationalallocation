// Cost rates are fractions except the fund's published % per year. Model in spending units.
function progressive(x,bands){
 let sum=0,start=0;
 for(const [end,pct] of bands){
  sum+=(Math.min(x,end??Infinity)-start)*pct;
  if(end==null||x<=end)break;
  start=end;
 }
 return sum;
}
function pricedOrders(m,currency){
 const {rates}=expensesBook.fx,unit=c=>c==='GBX'?'GBP':c;
 const fx=c=>rates[currency]/rates[unit(c)];
 const orders=[],service=[],custody=[],groups=new Map();
 let fund=0,unpriced=false;
 for(const a of m.accounts){
  const k=a.key,tariff=accountTariff(k,m.access.residence),account=tariff.account;
  let mutual=0;
  for(const z of a.rows){
   const w=z.weight/100,ccy=unit(z.fund.ccy),mf=z.fund.type==='mutual',cost=expensesBook.funds[z.id];
   if(mf)mutual+=w;
   fund+=w*cost.pct/1200;
   let min=0,fixed=0,pct=0,cap=Infinity,conversion=0,bands=null,maxPct=Infinity;
   const tr=tariff.trade;
   if(k==='XTBPL'){pct=tr.pct;min=tr.minEUR*fx('EUR')}
   else if(k==='VF'){pct=tr.USD.pct;cap=tr.USD.cap*fx('USD')}
   else if(k==='IB'&&a.protection.seat==='IE'){
    pct=ccy==='PLN'?.001:tr.IE.pct;min=tr.IE.min[ccy]*fx(ccy);
    fixed=(tr.IE.ETFExecutionExtraEUR[z.fund.venue]||0)*fx('EUR');
   }else if(k==='IB'&&m.access.residence!=='US'){
    // Pro Fixed for the US market. Estimate share count using the dated close
    // and cap AFTER applying the minimum. The domestic Lite rate does not apply.
    const us=tr.proUS;
    min=us.min*fx('USD');
    pct=us.share/expensesBook.usClose.funds[z.id].usd;
    maxPct=us.cap;
   }else if(k==='HL')fixed=tr.GBP[mf?'mutual':'ETF']*fx('GBP');
   else if(k==='HAPI')fixed=tr.USD.whole*fx('USD');
   else if(k==='STK'){min=tr.USD.min*fx('USD');pct=tr.USD.pct}
   else if(k==='ING'){
    fixed=(tr.EUR.flat+tr.EUR.venueExtra)*fx('EUR');pct=tr.EUR.pct;cap=(tr.EUR.cap-tr.EUR.flat)*fx('EUR');
   }
   if(currency!==ccy){
    if(tariff.fx==null)unpriced=true;
    else if(k==='HL')bands=tariff.fx.GBP.bands.map(([end,rate])=>[end&&end*fx('GBP'),rate]);
    else if(k==='STK')conversion=m.access.residence==='AU'?tariff.fx.AU.USD_per_AUD*rates.AUD/rates.USD:tariff.fx.NZ.pct;
    else conversion=tariff.fx.upper??tariff.fx;
   }
   const conversionMin=k==='STK'&&m.access.residence==='AU'&&currency!==ccy?tariff.fx.AU.minUSD*fx('USD'):0;
   orders.push({key:k,turnoverFree:k==='XTBPL'?tr.freeEUR*fx('EUR'):0,fundId:z.id,conversionMin,id:k+'-'+a.protection.code+'-'+z.id,w,min,fixed,pct,cap,conversion,bands,maxPct});
  }
  if(k==='HL'){
   const {ETF,mutual:mf}=tariff.custody.GBP,g=fx('GBP'),shares=a.weight/100-mutual;
   custody.push(x=>g*(Math.min(ETF.monthCap,x/g*shares*ETF.pct/12)+progressive(x/g*mutual,mf.bands)/12));
  }
  if(k==='XTBPL')custody.push(x=>Math.max(0,x*a.weight/100-tariff.custody.freeEUR*fx('EUR'))*tariff.custody.pct/12);
  if(k==='TD'){
   const q=account.CAD,g=fx('CAD');
   service.push((x,i,flow)=>i%3===0&&i>q.waivedIntroMonths&&x*a.weight/100<g*q.belowBalance&&flow*a.weight/100<g*q.waivedIfMonthlyPreauthorizedAtLeast?q.quarterly*g:0);
  }
  if(k==='VBS')service.push((x,i)=>i%12===0?account.USD.annual*fx('USD'):0);
 }
 for(const z of orders){
  if(!groups.has(z.key))groups.set(z.key,[]);
  groups.get(z.key).push(z);
 }
 return {orders,fund,service,custody,groups,unpriced};
}
function turnover(before,after){
 const delta=new Map();
 for(const x of before)delta.set(x.id,{...x,w:-x.w});
 for(const x of after)delta.set(x.id,{...x,w:x.w+(delta.get(x.id)?.w||0)});
 return [...delta.values()].filter(z=>Math.abs(z.w)>1e-10);
}
function tradingCost(orders,value){
 let trade=0,fx=0,minFx=0,turnover=0;
 if(value)for(const z of orders){
  const principal=Math.abs(value*z.w);
  if(z.turnoverFree)turnover+=principal;
  if(!z.turnoverFree||turnover>z.turnoverFree)trade+=z.fixed+Math.min(z.maxPct*principal,Math.max(z.min,Math.min(z.cap,z.pct*principal)));
  minFx=Math.max(minFx,z.conversionMin);
  fx+=z.bands?progressive(principal,z.bands):z.conversion*principal;
 }
 return {trade,fx:Math.max(minFx,fx)};
}
// The original answers stay fixed. Only time to first use changes, once per anniversary.
function calendar(v,plan,end){
 const {m,h,future,move,b}=plan,until=core.num(v.until);
 // A first deposit is a flow, not a balance to reuse at later reviews.
 const revalue=h.active||(!m.amount&&m.add>0);
 const dates=[0];
 // One-off contribution includes the reserve in the local target. Subsequent
 // payments fund only the outstanding amount through the next review.
 const firstOnly=!m.amount&&m.add>0&&m.local>0&&end>1&&until>0;
 if(firstOnly)dates.push(1);
 for(let month=12;month<=(h.active?end:Math.min(end,until*12));month+=12)dates.push(month);
 if(future&&!dates.includes(move))dates.push(move);
 dates.sort((a,b)=>a-b);
 const frames=[];
 let reference=m.amount;
 let last=null;
 for(const month of dates){
  const moved=future&&month>=move,base=moved?future:m;
  const p={...withHome(moved?nextResidence(v):v,b,h,month),until:Math.max(0,until-Math.floor(month/12))};
  const r=month===0?plan.r:core.allocate(p);
  const marker=[!!moved,r.stocks,r.bonds,r.cash,shortBonds(p),p.until===0,p.until<5,revalue?month:0].join('/');
  if(marker===last?.marker)continue;
  if(last&&revalue){
   const state={...plan,m:{...m,amount:reference}};
   reference=evaluatePath(v,state,[{...last,end:month}],1,0,core.num(v.draw),true).value;
  }
  const balance=revalue?Math.max(0,Math.round(reference)):base.amount;
  const topUp=firstOnly&&month===1&&!moved;
  const months=Math.min(12,end,future?move:12)-1;
  if(topUp){
   const c=m.concentration;
   p.remainingLocal=Math.max(0,(c.goal+.20*m.add*months-c.home-c.stocks)/months);
  }
  const full=topUp?model(p,r,0,m.add,base.access):month===0||moved&&month===move?base:model(p,r,balance,p.until?b.surplus-(month<h.term*12?h.payment:0):0,base.access);
  // A minimum holding period can rule out NEW subscriptions near the goal.
  // Existing holdings may still be held. Do not fabricate a new executable order.
  const current=full.stop?last.m:full;
  const weights=appliedWeights(current);
  if(full.stop){
   weights[1]=Math.min(weights[1],r.stocks);weights[0]=r.stocks-weights[1];weights[2]=r.bonds;weights[3]=r.cash;
  }
  const prices=pricedOrders(current,v.currency);
  const changes=topUp?[]:turnover(last?.prices.orders||[],prices.orders);
  last={marker,month,topUp,m:current,r,weights,prices,changes,estimate:!!full.stop};
  frames.push(last);
 }
 for(let i=0;i<frames.length;i++)frames[i].end=frames[i+1]?.month??end;
 return frames;
}
function evaluatePath(v,plan,frames,index,extra,draw,details,gross=false,initial=0,adaptive=false){
 const {b,h,move,future,m}=plan,row=scenarioRates[index],start=core.num(v.until)*12;
 const totals=()=>({fund:0,account:0,custody:0,trade:0,fx:0,total:0});
 const costs=totals(),first=totals(),points=[m.amount],debits=[];
 let value=m.amount+initial,empty=0,missing=0,atMove=null,startRate=null;
 const changes=[],idle=[];
 for(const f of frames){
  const {prices,weights}=f,baseGrowth=monthlyGrowth(row,weights);
  if(f.month===f.end)continue;
  const change=gross?{trade:0,fx:0}:tradingCost(f.changes,value);
  let prev=null,table,begin,end,tail;
  for(let i=f.month+1;i<=f.end;i++){
   // The first purchase remains invested when the saving rate changes.
   const growth=f.topUp?baseGrowth+(monthlyGrowth(row,appliedWeights(m))-baseGrowth)/(i-1):baseGrowth;
   if(adaptive&&i>start&&(i-1-start)%12===0&&value>0){
    const rate=12*draw/value;
    if(startRate===null)startRate=rate;
    const adjusted=guardrail(startRate,rate,draw);
    if(adjusted!==draw)changes.push({year:(i-start-1)/12+1,from:draw,to:adjusted});
    draw=adjusted;
   }
   const flow=(i<=start?b.surplus-b.deficit+extra:-draw)-(i<=h.term*12?h.payment:0);
   if(flow!==prev){
    prev=flow;
    begin=i;end=i<=start?Math.min(f.end,start,h.payment&&i<=h.term*12?h.term*12:Infinity):f.end;
    table=recurringCosts(prices,flow,end-i+1,gross);
    const remainder=(end-i+1)%12;
    tail=remainder&&flow>0&&!gross?recurringCosts(prices,flow,remainder,false):null;
   }
   const recurring=tail&&end-i<tail.length?tail[tail.length-1-end+i]:table[(i-begin)%table.length];
   const waiting=Math.min(value,recurring.idle);
   const idleCost=waiting*(growth-1);
   let fund=gross?0:(value-waiting)*prices.fund;
   let account=0;
   if(!gross&&value)for(const service of prices.service)account+=service(value,future&&f.month>=move?i-move:i,flow);
   let custody=0;
   if(!gross&&value)for(const charge of prices.custody)custody+=charge(value-waiting);
   let trade=recurring.trade+(i===f.month+1?change.trade:0);
   let fx=recurring.fx+(i===f.month+1?change.fx:0);
   // Do not bill trades on unfunded withdrawals. Prorate the last partial month.
   const available=value*growth-idleCost+Math.max(0,flow),needed=fund+account+custody+trade+fx+Math.max(0,-flow);
   if(needed>available){
    const paid=available/needed;
    fund*=paid;account*=paid;custody*=paid;trade*=paid;fx*=paid;
   }
   const total=fund+account+custody+trade+fx;
   const next=value*growth+flow-total-idleCost;
   if(next<0){
    missing-=next;
    if(!empty)empty=i;
    if(!details&&missing>1e-8)return {value:0,missing};
   }
   value=Math.max(0,next);
   if(details){
    debits.push(total);idle.push(idleCost);costs.custody+=custody;
    costs.fund+=fund;costs.account+=account;costs.trade+=trade;costs.fx+=fx;costs.total+=total;
    if(i===12)Object.assign(first,costs);
    if(future&&i===move)atMove=value;
    if(i%12===0)points.push(value);
   }
  }
 }
 return {value,missing,empty,points,debits,idle,changes,atMove,costs,first,rate:rateFor(row,frames[0].weights),
  after:rateFor(row,(frames.find(f=>f.month===move)||frames[0]).weights)};
}
function project(v,plan,{gross=false}={}){
 // A supplied surplus override is a new payment with an already signed loan.
 const surplusDelta=plan.b.surplus-core.budget(v).surplus;
 if(surplusDelta){
  v={...v,net:core.num(v.net)+surplusDelta};
  plan=build(v,plan.date,{...plan.h,monthly:plan.h.monthly+surplusDelta});
 }
 const {m,future,move}=plan,years=core.num(v.until),spendingYears=core.num(v.duration);
 const draw=spendingYears?core.num(v.draw):0,principal=m.amount,purchase=spendingYears?0:core.num(v.purchase);
 const frames=calendar(v,plan,(years+spendingYears)*12);
 const frameAt=month=>frames.findLast(f=>f.month<=month);
 const run=(add,d,index=1,full=true,initial=0)=>{
  if(add||initial){
   const option={...v,net:core.num(v.net)+add,capital:core.num(v.capital)+initial};
   const changed=build(option,plan.date,add?{...plan.h,monthly:plan.h.monthly+add}:null);
   if(!changed.ready)return {missing:Infinity,value:0};
   return evaluatePath(option,changed,calendar(option,changed,(years+spendingYears)*12),index,0,d,full,gross);
  }
  return evaluatePath(v,plan,frames,index,0,d,full,gross);
 };
 const paths=scenarioRates.map((row,i)=>run(0,draw,i));
 const gap=Math.max(0,Math.ceil(purchase-paths[1].value-1e-8));
 const feasible=z=>z.missing<=1e-8&&z.value>=purchase-1e-8;
 function boundary(ok,high){
  let lo=0,hi=Math.max(1,Math.ceil(high));
  while(ok(hi)&&hi<Number.MAX_SAFE_INTEGER/2)hi*=2;
  while(hi-lo>1){const mid=Math.floor((hi+lo)/2);if(ok(mid))lo=mid;else hi=mid}
  return lo;
 }
 // Order minima and capped custody make the net path nonlinear. Search integer cash flows.
 let extra;
 const contribution=()=>years&&!feasible(paths[1])?1+boundary(n=>!feasible(run(n,draw,1,false)),(gap+paths[1].missing)/(12*years)):0;
 const maxDraw=spendingYears?boundary(n=>feasible(run(0,n,1,false)),draw):null;
 const initial=frames[0].weights,later=future?frameAt(move).weights:initial;
 let shortfall,adaptive;
 function correction(){
  if(feasible(paths[1]))return {capital:0,delay:0};
  const capital=1+boundary(n=>!feasible(run(0,draw,1,false,n)),gap+paths[1].missing);
  let delay=null;
  for(let i=1;i<=60-years;i++){
   if(years+i>=3&&['knowledge','appetite','owned','stock25','band'].some(k=>v[k]==null||v[k]===''))break;
   const option={...v,until:years+i};
   const next=build(option,plan.date);
   if(next.ready&&feasible(evaluatePath(option,next,calendar(option,next,(years+i+spendingYears)*12),1,0,draw,false,gross))){delay=i;break}
  }
  return {capital,delay};
 }
 return {get shortfall(){return shortfall??=correction()},
  get adaptive(){return adaptive??=spendingYears?scenarioRates.map((_,i)=>evaluatePath(v,plan,frames,i,0,draw,true,gross,0,true)):[]},
  get schedule(){
   return frames.filter(f=>!f.month||f.topUp).flatMap(f=>{
    const rows=cadence(f.prices,m.add,Math.min(12,f.end)-f.month);
    for(const z of rows)for(const p of z.purchases)p.month+=f.month;
    return rows;
   });
  },
  frames,paths,purchase,gap,get extra(){return extra??=contribution()},maxDraw,years,spendingYears,add:m.add,draw,principal,initial,later,
  weightsAt:month=>frameAt(month).weights,modelAt:month=>frameAt(month).m,run};
}

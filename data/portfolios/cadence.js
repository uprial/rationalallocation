// Allocate by outstanding target. Settle the residual at the year end or on a change of mandate.
function cadence(prices,flow,months=12,detail=true){
 const rows=[];
 if(flow<=0)return rows;
 for(const [key,orders] of prices.groups){
  const total=orders.reduce((s,z)=>s+z.w,0),monthly=flow*total;
  const cost=(amount,z)=>z.turnoverFree&&amount<=z.turnoverFree?0:z.fixed+Math.min(z.maxPct*amount,Math.max(z.min,Math.min(z.cap,z.pct*amount)));
  const one=orders.reduce((s,z)=>s+cost(flow*z.w,z),0);
  let every=1,score=Infinity,fees=0;
  for(const period of [1,3,6,12]){
   const trade=orders.reduce((s,z)=>s+cost(flow*period*z.w,z),0);
   const ratio=trade/(period*monthly);
   // Never defer beyond month 12, even if the minimum is still expensive.
   if(ratio>.005&&period!==12)continue;
   const candidate=trade*12/period+monthly*.04*(period-1)/2;
   if(candidate<score){score=candidate;every=period;fees=trade*12/period}
   if(!trade)break;
  }
  const row={key,every,fees,monthly:one*12,amount:monthly,orders,purchases:[]};
  if(detail){
   for(let start=0;start<months;start+=every){
    const count=Math.min(every,months-start);
    for(const z of orders.slice().sort((a,b)=>b.w-a.w))
     row.purchases.push({id:z.fundId,amount:count*flow*z.w,month:start+count});
   }
  }
  rows.push(row);
 }
 return rows;
}
function recurringCosts(prices,flow,months,free){
 const zero={trade:0,fx:0,idle:0};
 if(free||!flow)return [zero];
 if(flow<0)return [{...tradingCost(prices.orders,flow),idle:0}];
 const cost=Array.from({length:Math.min(months,12)},()=>({...zero}));
 for(const row of cadence(prices,flow,12,false)){
  const {every,amount,orders}=row;
  const fee=tradingCost(orders,flow*every);
  for(let i=0;i<cost.length;i++){
   cost[i].idle+=(i%every)*amount;
   if((i+1)%every===0||i+1===cost.length){
    const part=(i+1)%every?tradingCost(orders,flow*((i+1)%every)):fee;
    cost[i].trade+=part.trade;cost[i].fx+=part.fx;
   }
  }
 }
 return cost;
}
function guardrail(start,now,draw){
 if(!start||!now)return draw;
 return now>1.2*start?Math.floor(draw*.9):now<.8*start?Math.ceil(draw*1.1):draw;
}

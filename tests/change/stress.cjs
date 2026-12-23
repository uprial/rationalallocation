'use strict';
// Deterministic cash flow stress cases. The reference rates are independent of project().
const {profile,low,high,units,date,audit,write}=require('./support.cjs');
const {build,project,accessFor}=require('./plans.cjs');
const euStates=Object.keys(require('../fixtures/regions.json').EU);
const assert=require('node:assert/strict');

const {supported}=require('./support.cjs');
// Check the reason for every refusal, separately from the form's early-stop logic.
// Eligibility here means that an offer is present in our evidence catalogue.
const {offer}=require('./plans.cjs');
const {allocate,budget,planHousing:housing,inMonths}=require('../../dist/logic');
function verifyReason(v,stop){
 const before=stop.replace(/^move-/,''),moves=stop!==before;
 const b=budget(v),h=housing(v,b),r=allocate(v);
 const month=inMonths(v.moveDate,date);
 const left=Math.max(0,v.until-month/12),duration=Math.min(v.duration,v.duration+v.until-month/12);
 const after={...v,country:v.future,living:v.future,permit:v.futurePermit,until:left,duration};
 const w=moves?after:v;
 const x=accessFor(w);
 const has=k=>x.candidates.some(a=>offer(w,x,a,k));
 const any=keys=>keys.split(' ').some(has);
 const all=keys=>keys.split(' ').every(has);
 const us=x.family==='US';
 const stocks=us?has('VT')||all('VTI VXUS')||all('FSKAX FTIHX')||all('SWTSX SWISX SFENX'):any('VWCE VWCE_AS VWRA VWRA_CH VWRP FWRA FWIA SPYI')||all('VUAA EXUS IS3N')||all('SWGL SWEM');
 const short=w.until<=5&&!(w.until===0&&w.duration>=30);
 const c=['QAR','SAR','OMR','BHD'].includes(w.currency)?'USD':w.currency==='GIP'?'GBP':w.currency;
 const bonds=us?short?has('SGOV'):any('BND SWAGX FXNAX'):short?['USD','AED'].includes(c)?has('IB01'):c==='GBP'?has('IGLS'):any((c==='CHF'?'IBTC ':'')+'IBCA IBGS IBGS_AS SWB'):['USD','AED'].includes(c)?any('AGGU VAGU'):c==='GBP'?any('AGBP VAGS'):any((c==='CHF'?'AGGS VAGX ':'')+'EUNA AGGH VAGF SWB');
 switch(before){
  case 'passport':assert(['LI','NO','IS'].includes(w.country)&&w.citizens.some(id=>id==='RU'||id==='BY'));break;
  case 'us':assert(w.country!=='US'&&w.citizens.includes('US'));break;
  case 'country':assert(!supported(w));break;
  case 'product':assert(!stocks&&!bonds);break;
  case 'bonds':assert(r.bonds>0&&!bonds);break;
  case 'equity':assert(r.stocks>0&&!stocks);break;
  case 'excluded':assert(x.venuePool.length&&x.venuePool.every(k=>v.exclusions.includes(k)));break;
  case 'housing':assert(h.gap||(!h.liquid&&!h.monthly));break;
  case 'time':assert(!v.until&&(!v.duration||!h.liquid));break;
  case 'budget':assert(b.missing||(!b.free&&!b.surplus));break;
  case 'amount':{
   assert(moves&&month>0&&month<12*(v.until+v.duration));
   const stay={...v,moving:false},plan=build(stay,date);
   assert(plan.ready);
   const costs=project(stay,plan).paths[1];
   let val=h.liquid;
   for(let j=1;j<=month;j++){
    const risk=allocate({...v,until:Math.max(0,v.until-Math.floor((j-1)/12))});
    const growth=(1+(4*risk.stocks+risk.bonds)/10000)**(1/12);
    val=Math.max(0,growth*val+(j<=v.until*12?v.net-v.expense:-v.draw)-(j<=h.term*12?h.payment:0)-costs.debits[j-1]-costs.idle[j-1]);
   }
   assert(Math.round(val)===0&&(left===0||v.net<=v.expense));
   break;
  }
  default:throw Error('unreviewed reason '+stop);
 }
}

// Keep the full set of generated answers stable even if the country directory is reordered.
const cohort=require('node:crypto').createHash('sha256');
let n=7813;const rand=nmax=>{n=Math.imul(n,1664525)+1013904223>>>0;return Math.floor(n/4294967296*nmax)},pick=a=>a[rand(a.length)];
const countries=[...euStates,'US','AE','AU','CH','QA','NO','LI','IS'];
const stats={seed:n,total:0,plans:0,after:0,stops:{},errors:0,months:0};
const mistakes=[];
for(let i=0;i<18000;i++){
 const c=pick(countries),id=pick([c,'BY','RU','UA','GB','UA+RU',c+'+BY']),capital=rand(5000000)+10000;
 const expense=1+rand(5000),net=rand(3)?rand(11000):expense;
 const future=pick(countries.filter(k=>k!==c));
 const patch={...pick([low,high,{}]),until:pick([0,1,2,4,5,6,9,10,15,20,25,32,55,60]),duration:pick([0,1,2,6,9,26,30,40,60]),income:rand(5),capital,net,expense,existing:rand(expense),debt:rand(5000),draw:1+rand(8000),currency:pick([units[c],'EUR','GBP','CHF','USD','CAD']),destination:pick([c,'US','DE','FR',future]),permit:'temporary',noETF:rand(14)===0,housing:rand(4),cost:rand(10000)/1000,down:1+rand(80000)/1000,price:rand(600000),term:1+rand(40),rate:rand(12000)/1000,houseCountry:c};
 if(rand(4)===0)Object.assign(patch,{moving:true,future,moveDate:new Date(Date.UTC(2026,12+rand(300),1)).toISOString().slice(0,7)});
 const v=profile(c,id,patch);
 if(rand(3)===0){
  // Preserve the original PRNG call count when adding a broker.
  const expat=['AE','QA','CH'].includes(c);
  const oldEeaBlock=['LI','NO','IS'].includes(c)&&v.citizens.some(k=>k==='RU'||k==='BY');
  const pool=expat?['EXP']:oldEeaBlock?[]:accessFor(v).candidates.filter(k=>k!=='ING'&&k!=='XTBPL');
  if(pool.length>1)v.exclusions=[pick(pool)];
  v.unavailable=pool.flatMap(k=>['VWCE','VWRA','VWRP','VWCE_AS','FWRA','SPYI','VT','BND','AGGU','EUNA','VUAA','EXUS','IS3N','VTI','FXNAX'].filter(()=>rand(9)<3).map(id=>k+'-'+id));
 }
 cohort.update(JSON.stringify(v,Object.keys(v).sort())+'\n');
 if(v.noETF)v.unavailable=[...new Set([...(v.unavailable||[]),...require('./support.cjs').unavailableEtfs])];
 delete v.noETF;
 stats.total++;
 try{
  const p=build(v,date);audit(v,p);
  if(!p.ready){verifyReason(v,p.stop);stats.stops[p.stop]=(stats.stops[p.stop]||0)+1;continue}
  stats.plans++;if(p.future)stats.after++;
  const {h,b}=p;
  if(h.active){assert(h.stressPay<=h.cap);assert(h.stressPay>=h.payment);assert.equal(h.need,h.fees+h.down);if(h.price)assert.equal(h.equity+h.liquid+b.reserve,h.netAssets)}
  const sim=project(v,p);
  const recalc=(add,draw,scenario)=>{
   const rates=[[-.02,-.01,-.015],[.04,.01,0],[.065,.025,.005]][scenario];
   const debit=(add||draw!==v.draw?sim.run(add,draw,scenario):sim.paths[scenario]);
   let growth;
   let count=0,x=h.liquid,miss=0,first=0;
   for(let j=1;j<=12*(v.until+v.duration);j++){
    if(j%12===1||j===p.move+1){
     const risk=allocate({...v,until:Math.max(0,v.until-Math.floor((j-1)/12))});
     const [w,l,b,c]=sim.weightsAt(j-1);
     assert.equal(risk.stocks,w+l);const deposit=sim.modelAt(j-1).hold.filter(z=>z.deposit).reduce((s,z)=>s+z.weight,0);assert.equal(risk.bonds,b+deposit);assert.equal(risk.cash+deposit,c);
     growth=Math.pow(1+(rates[0]*risk.stocks+(scenario===0?0.01*l:0)+rates[1]*b+rates[2]*c)/100,1/12);
    }
    x=x*growth-debit.debits[j-1]-debit.idle[j-1]+(j<=12*v.until?net-expense+add:-draw)-(j<=12*h.term?h.payment:0);
    if(x<0){if(!first)first=j;miss-=x;x=0}
    if(j%12===0&&add===0&&draw===v.draw)assert(Math.abs(x-sim.paths[scenario].points[j/12])<0.005);
    count++;
   }
   stats.months+=count;
   return {x,miss,first};
  }
  for(const s of [0,1,2]){
   const check=recalc(0,v.draw,s);
   assert(Math.abs(sim.paths[s].missing-check.miss)<.005);
   assert.equal(sim.paths[s].empty,check.first);
  }
  if(v.duration){
   if(sim.maxDraw){
    assert(recalc(0,sim.maxDraw,1).miss<.01);
    // Even a sub-cent shortage means that the next whole unit is infeasible.
    assert(recalc(0,sim.maxDraw+1,1).miss>0);
   }
   if(v.until&&sim.extra){
    assert(recalc(sim.extra,v.draw,1).miss<.01);
    assert(recalc(sim.extra-1,v.draw,1).miss>0);
   }
  }
 }catch(err){
  stats.errors++;
  if(mistakes.length<10)mistakes.push({v,error:err.stack.slice(0,400)});
 }
}
stats.inputDigest=cohort.digest('hex');
assert.equal(stats.inputDigest,'903496e02bd87b42560bfe8979151ee0b4c8d76daf4eb623dd8f1097029f1112','Stress cohort changed');
console.log('Projection stress tests',stats);
write('stress',{stats,mistakes});
assert.equal(stats.errors,0,JSON.stringify(mistakes));

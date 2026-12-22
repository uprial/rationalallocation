'use strict';
const assert=require('node:assert/strict'),fs=require('fs');
const {riskAverage,allocate}=require('../../dist/logic');
const original=require('../fixtures/originals.json');
const comparison=[];
for(const p of original.profiles){
 const r=riskAverage(p.vg,p.sc);
 assert.equal(r.vScore,p.originalScore);assert.deepEqual(r.vanguard,p.vanguard);
 assert.equal(r.schwab[0],p.schwabStocks);
 const ra=[r.stocks,r.bonds,r.cash];
 assert.deepEqual(ra,r.vanguard.map((n,i)=>(n+r.schwab[i])/2));
 comparison.push({title:p.title,vg:p.vg,sc:p.sc,...r,ra});
}
// Independent transcription of the Schwab grid, pp. 2–4.
let n=0;
for(const [a,i] of [1,3,7,10].entries())for(const [b,j] of [0,1,4,8].entries())
for(const [c,k] of [0,2,4,6].entries())for(const [d,l] of [0,4,8].entries())
for(const [e,m] of [0,3,6,8].entries())for(const [f,o] of [0,2,5,8].entries())for(const [g,p] of [0,3,6,8,10].entries()){
 const h=i+j,q=k+l+m+o+p;
 const row=h<3?[]:h<5?[19,32]:h===5?[16,25,36]:h<10?[13,21,29,38]:h<14?[12,19,27,35]:[11,18,25,32];
 const expected=h<3?[0,40,60]:[[20,50,30],[40,50,10],[60,35,5],[80,15,5],[95,0,5]][row.filter(t=>q>=t).length];
 const r=riskAverage('55565431141',[a,b,c,d,e,f,g].map(x=>x+1));
 assert.equal(r.horizon,h);assert.equal(r.sScore,h<3?null:q);assert.deepEqual(r.schwab,expected);n++;
}
const scores=[[0,1,3,5,8],[0,1,3,5,7],[1,2,3,4,5],[0,1,4,7,12,17],[1,2,3,4,5],[1,3,5,6],[1,3,5],[5,4,3,2,1],[5,4,3,2,1],[1,3,5,6],[6,5,3,1,0]];
let opts=new Map([[0,'']]);
for(const line of scores){
 const next=new Map();
 for(const [score,s] of opts)line.forEach((v,i)=>next.set(score+v,s+(i+1)));
 opts=next;
}
for(const [score,s] of opts){
 const r=riskAverage(s,'1111111');
 assert.equal(r.vScore,score);assert.equal(r.vanguard[0],score>=71?100:score>=62?80:score>=55?70:score>=49?60:score>=42?50:score>=36?40:score>=29?30:score>=23?20:0);
}
assert(opts.has(69)&&opts.has(70)&&opts.has(71));
let variations=0;
for(let until=0;until<=60;until++)for(let duration=0;duration<=60;duration++)for(let i=0;i<40;i++){
 const v={until,duration,income:i%5,holding:i%5,experience:i%5,bond:i%4,range:i%3,flight:i%5,tip:i%5,reaction:i%4,smooth:i%5,knowledge:i%4,appetite:i%3,owned:i%4,stock25:i%4,band:i%5};
 const r=allocate(v);
 assert.equal(r.stocks+r.bonds+r.cash,100);assert.equal(r.vScore,scores[0][duration<=2?0:duration<=5?1:duration<=10?2:duration<=15?3:4]+scores[3][until<=1?0:until<=2?1:until<=5?2:until<=10?3:until<=15?4:5]+scores[1][v.holding]+scores[2][v.experience]+5-v.income+scores[5][v.bond]+scores[6][v.range]+scores[7][v.flight]+scores[8][v.tip]+scores[9][v.reaction]+scores[10][v.smooth]);
 assert.equal(r.horizon,(until<3?1:until<6?3:until<=10?7:10)+(duration<2?0:duration<6?1:duration<=10?4:8));
 for(const [j,key] of ['stocks','bonds','cash'].entries())assert.equal(r[key]*2,r.vanguard[j]+r.schwab[j]);
 variations++;
}
console.log('Vanguard scores',opts.size,'Schwab',n,'risk profiles',variations,'originals',comparison.length);
if(process.env.QA_OUT)fs.writeFileSync(process.env.QA_OUT+'/comparison.json',JSON.stringify(comparison,null,2));

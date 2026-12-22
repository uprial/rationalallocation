'use strict';
// Deliberately independent of the page templates. Never refresh the reference from the build.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const read=f=>fs.readFileSync(path.join(__dirname,'../../dist',f));
const digest=x=>createHash('sha256').update(x).digest('hex');
const alert='\x1b[1;31m🔴 ПРОИЗОШЛО СТРАШНОЕ! Текст тир-0 под угрозой. Остановить правку и спросить владельца, что делать.\x1b[0m';
const reference=fs.readFileSync(path.join(__dirname,'../fixtures/tier0.json'));
assert.equal(digest(reference),'bf4df98e3d2d0a29753c077952e48c7862120f0d48af0a29d1e2f2468a6ad155',alert);
const ref=JSON.parse(reference),b=ref.brochure;
const app=read('app.js').toString();
const blocks=html=>html.replace(/<[^>]*>/g,' ').replace(/\s+/g,' ').trim();
const within=(s,tag)=>[...s.matchAll(new RegExp('<'+tag+'(?: [^>]*)?>([\\s\\S]*?)</'+tag+'>','g'))].map(m=>m[1]);
function checkBrochure(html){
 const articles=within(html,'article');
 assert.equal(articles.length,1);
 assert.match(html,/<article\b[^>]*data-tier="0"/);
 const s=articles[0];
 assert.equal(blocks(s),[b.title,b.question,...b.points,...b.warning,...b.table.flat(),...b.credit].join(' '));
 assert.deepEqual(within(s,'h1').map(blocks),[b.question]);
 assert.deepEqual(within(within(s,'ol')[0],'li').map(blocks),b.points);
 assert.deepEqual(within(within(s,'ul')[0],'li').map(blocks),b.warning);
 const cells=row=>[...row.matchAll(/<t[hd]\b[^>]*>([\s\S]*?)<\/t[hd]>/g)].map(m=>blocks(m[1]));
 assert.deepEqual(within(s,'tr').map(cells),b.table);
 assert(html.includes('href="'+ref.post+'"'));
 assert.deepEqual(b.credit,['Ilya Roslyakov']);
 assert.deepEqual(within(s,'address').map(blocks),b.credit);
 assert.doesNotMatch(html,/mailto:|@|telegram|t\.me\/|\.png\b|\.jpe?g\b|print-copy/i);
 for(const img of ref.originals){
  const archive=path.join(__dirname,'../../assets/rial',img.file);
  assert.equal(digest(fs.readFileSync(archive)),img.sha256,img.file);
  assert(!html.includes(img.file)&&!html.includes(img.source));
  assert(!fs.existsSync(path.join(__dirname,'../../dist',img.file)));
 }
}
function checkMethod(html,language){
 const expected=ref.methodology[language];
 assert.equal(within(html,'p')[0],expected);
 assert.match(html,/^<p data-tier="0">/);
 assert.equal(html.split(expected).length,2);
 assert.match(html,/<details class="methodology"><summary>[^<]+<\/summary><h3>Vanguard \+ Charles Schwab<\/h3>/);
 assert(html.includes('Vanguard Investor Questionnaire')&&html.includes('Schwab Investor Profile Questionnaire'));
}
function run(){
 const failed=[];
 function test(id,check){
  try{check();console.log(id,'OK')}catch(err){failed.push(id);console.error(alert,id,err.message.slice(0,200))}
 }
 test('T0.1 Брошюра',()=>{
  const html=read('brochure.html').toString();checkBrochure(html);
  for(const sample of ['<a href="mailto:test@example.org"></a>','<a href="https://t.me/test"></a>','<img src="poster.png">'])
   assert.throws(()=>checkBrochure(html+sample));
  // Negative controls operate only on temporary strings in the test process.
  for(const sample of [b.question,...b.points,...b.warning,...b.table.flat(),...b.credit])
   assert.throws(()=>checkBrochure(html.replaceAll(sample,'[omitted]')),/Expected/);
 });
 for(const lang of ['ru','en'])test('T0.2 Методика '+lang,()=>{
  const code=app.match(/function methodology\(\)\{[\s\S]*?\n\}/)[0];
  const html=vm.runInNewContext(code+'\nmethodology()',{ext:(u,t)=>t,t:(ru,en)=>lang==='ru'?ru:en,evidence:{},accountBook:{},register:{d:{}}});
  checkMethod(html,lang);
  assert.throws(()=>checkMethod('<p>Before</p>'+html,lang));
  assert.throws(()=>checkMethod(html.replace(ref.methodology[lang],'[omitted]'),lang));
 });
 test('T0.3 Единая справка и брошюра в шапке',()=>{
  const header=app.slice(app.indexOf("$('#nav').innerHTML"),app.indexOf("$('#foot').innerHTML"));
  for(const key of ["button('how'",'href="brochure.html"','Брошюра'])assert(header.includes(key),key);
  assert.equal(app.split('href="brochure.html"').length,2);
  assert.doesNotMatch(app,/button\('(?:menu|method)'/);
  assert.match(app,/case 'how':modal\(d.how,methodology\(\)\)/);
 });
 assert.deepEqual(failed,[],alert);
}
run();

// T0.4 The promise at the beginning of the methodology is reflected in actual orders.
const {profile,high,low,date,audit}=require('./support.cjs');
const {build}=require('../../dist/portfolio');
function plan(patch){
 const v=profile('DE','DE',patch);
 const p=build(v,date);audit(v,p,true);
 for(const row of p.m.pieces.filter(z=>z.kind!=='cash'))
  assert(row.broker&&row.fund.ticker&&row.weight>0);
 return p;
}
const current=plan({});
assert.deepEqual(current.m.accounts.map(a=>a.key),['IB','T212']);
assert.deepEqual(plan({capital:24000}).m.accounts.map(a=>a.key),['IB']);
assert(current.m.pieces.some(r=>r.id==='EUNA'));
assert(plan({until:4,duration:0}).m.pieces.some(r=>r.id==='IBCA'));
assert(plan(low).r.stocks<current.r.stocks&&plan(high).r.stocks>current.r.stocks);
console.log('T0.4 Срок цели, риск и капитал влияют на покупки и доли OK');

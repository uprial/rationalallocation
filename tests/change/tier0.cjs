'use strict';
// Deliberately independent of the page templates. Never refresh the reference from the build.
const fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const assert=require('node:assert/strict'),{createHash}=require('node:crypto');
const read=f=>fs.readFileSync(path.join(__dirname,'../../dist',f));
const digest=x=>createHash('sha256').update(x).digest('hex');
const alert='\x1b[1;31m🔴 ПРОИЗОШЛО СТРАШНОЕ! Текст тир-0 под угрозой. Остановить правку и спросить владельца, что делать.\x1b[0m';
const reference=fs.readFileSync(path.join(__dirname,'../fixtures/tier0.json'));
assert.equal(digest(reference),'04458d3f2424a9d5e60804db1f6ec787c39e6fb89bb4fc4b1d083b60d6b5f11d',alert);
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
 test('T0.5 Оригинальные баллы Vanguard, Schwab и равное среднее',()=>{
  const text=read('logic.js').toString();
  const formula=text.slice(text.indexOf('// Vanguard Investor Questionnaire'),text.indexOf('// One answer sequence'));
  assert.equal(digest(formula),'c75dfdd0c70a20561d013f7b084ff6151458607deb575c0378532e61616c7883',alert);
  for(const old of ['vPoints','sPoints','/2','thresholds','vanguard','schwab'])
   assert.notEqual(digest(formula.replaceAll(old,'[changed]')),digest(formula));
  require('./averaging.cjs');
 });
 assert.deepEqual(failed,[],alert);
}
run();

// T0.4. The independent acceptance checks run on the assembled planner.
for(const [file,expected] of [
 ['./mandate.cjs','45ad9ff3278d8330c864705a259456fbb04c00111d402cef9573ff8a105acf60'],
 ['../fixtures/routes-v28.json','9b5e3987dd69ea0e66384fd6d127b66ae7771c2583f1f9975466236df5b93cae']
])assert.equal(digest(fs.readFileSync(path.resolve(__dirname,file))),expected,alert);
require('./mandate.cjs');

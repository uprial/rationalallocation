'use strict';
// Same profiles and questions for both versions. A technical failure is never scored as a policy result.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {profile,high,date}=require('./support.cjs');
const {EU,FVEY}=require('../fixtures/regions.json');
function assess(site){
 const {build,project,scenarioRates}=require(path.join(site,'portfolio'));
 const {allocate}=require(path.join(site,'logic'));
 const de=profile('DE','DE',{...high,capital:300000,net:4250,expense:2000,draw:2000,until:20,duration:60});
 const plan=v=>{const p=build(v,date);assert(p.ready,[v.country,v.citizens,p.stop].join('/'));return p};
 const sim=project(de,plan(de));
 const swed=plan({...profile('LT','BY'),exclusions:['IB','LY','T212']});
 const standard=plan(profile('LT','BY'));
 const active=z=>z.id==='SWB'||z.fund?.active;
 let routing=0,local=0,bonds=0,pairs=0,allZones=0;
 for(const [country,currency] of Object.entries({...EU,...FVEY}))for(const pass of ['RU','BY']){
  const v=profile(country,pass,{currency,duration:30,capital:520000}),p=build(v,date);
  pairs++;
  if(!p.ready)continue;
  const {m}=p;
  routing+=Number(m.accounts.length>0&&m.pieces.every(z=>!z.broker||z.url&&z.fund.ticker));
  local+=Number(m.local>0);
  bonds+=Number(m.blocks.some(z=>z.anchor)&&m.blocks.filter(b=>b.kind==='bonds').length===2);
  if(m.regions?.filter(x=>x.goal).every(x=>x.count>=x.goal))allZones++;
 }
 const annual=Array.from({length:21},(_,y)=>{
  const w=sim.weightsAt(y*12),r=allocate({...de,until:20-y});
  return w[0]+w[1]===r.stocks&&w[2]===r.bonds&&w[3]===r.cash;
 }).filter(Boolean).length;
 const caps=[30,60].filter(years=>{
  const v=profile('DE','DE',{...high,capital:606000,expense:2000,until:0,duration:years,draw:8000});
  return project(v,plan(v)).maxDraw<=600000*(years===30?.03:.02)/12;
 }).length;
 const homes=[2,3].filter(housing=>plan({...de,housing,capital:230000,houseCountry:'DE',price:housing===3?320000:100000,down:20,rate:5,net:4300,cost:6.5,term:25}).h.equityShare<=20).length;
 const rows=[];
 const add=(name,detail,...scores)=>rows.push({name,detail,scores});
 add('Норма сбережений 20–70%','План использует фактический остаток. Ограничения диапазоном нет.');
 add('Реальная доходность до 5%','Центральный сценарий до '+Math.max(...scenarioRates[1])*100+'%. Оптимистичный до '+Math.max(...scenarioRates[2])*100+'%.',Number(Math.max(...scenarioRates[1])<=.05),Number(Math.max(...scenarioRates[2])<=.05));
 add('Индексные фонды','Индексный выбор в обычном сценарии LT. При единственном Swedbank активное управление обозначено и ограничено облигациями.',Number(!standard.m.pieces.some(active)),Number(swed.m.pieces.filter(active).every(z=>z.kind==='bonds'&&z.fund.active)));
 add('Без спекуляций','В проверенном портфеле используются только фонды и деньги.',Number(plan(de).m.pieces.every(z=>!z.broker||z.fund.type==='mutual'||z.fund.isin&&require(path.join(site,'catalog')).listings[z.id])));
 add('Издержки и снятия','Вычет комиссий '+(sim.paths[1].costs?.total>0?'есть':'отсутствует')+'. В пределах 3% и 2% в '+caps+' из 2 примеров. Фиксированного потолка нет.',Number(sim.paths[1].costs?.total>0),caps);
 add('Риск к началу снятий','Среднее оригинальных анкет совпало в '+annual+' из 21 годовой точки. Отдельной коррекции после начала снятий нет.',annual);
 add('Диверсификация брокеров','Конкретный план в '+routing+' из '+pairs+' пар. Все регионы с двумя счетами в '+allZones+' случаях. Целевое число и фактическое покрытие учитываются отдельно.',routing,Number(!!plan(de).m.regions),allZones);
 add('Подтверждения доходов и движение капитала','Документы о доходах и переводы пользователя не моделируются.');
 add('Налоговое резидентство','Юрисдикция учитывается при допуске. Оптимизации налогов нет.');
 add('Акции, облигации и недвижимость','Местная доля акций в '+local+' из 64 пар. Два блока облигаций в '+bonds+' из 64. Ограничение жилья выполнено в '+homes+' из 2 покупок.',local,bonds,homes);
 add('Гибкость выплат',sim.adaptive?'Отдельно показан сценарий с ежегодной коррекцией выплат.':'Выплаты заданы в сегодняшних ценах. Автоматического сокращения выплат в кризис нет.');
 return rows;
}
const assessHere=()=>assess(path.resolve(__dirname,'../../dist'));
if(require.main===module&&process.argv[2]==='--snapshot'){
 console.log(JSON.stringify(assess(path.resolve(process.argv[3])),null,2));
}else{
 const out=process.env.QA_OUT,prev=process.env.RA_PREVIOUS_DIST;
 const current=assessHere(),currentNames=current.map(r=>r.name);
 const before=prev?assess(path.resolve(prev)):require('../fixtures/brochure-baseline.json').map((scores,i)=>({name:currentNames[i],scores}));
 const changes={'+':'Улучшение','−':'Ухудшение','=':'Без изменений','?':'Вне расчёта'};
 assert.equal(current.length,11);assert.equal(before.length,11);
 const rows=current.map(({name,detail,scores},i)=>{
  const ref=before[i].scores;
  assert.equal(name,before[i].name);assert.equal(scores.length,ref.length);
  const delta=scores.some((v,j)=>v<ref[j])?'−':scores.some((v,j)=>v>ref[j])?'+':scores.length?'=':'?';
  return {name,detail,before:ref,after:scores,delta};
 });
 const baseline=prev?process.env.RA_PREVIOUS_COMMIT||'предыдущая сборка':'контрольная версия 4ca14c7';
 const regressions=rows.filter(x=>x.delta==='−');
 const md=['# Проверка по брошюре','','База сравнения — '+baseline+'. Сопоставлены одинаковые входные данные. Неизменившийся показатель не означает полного соответствия.','',
  '**Ухудшения по смыслу — '+regressions.length+'**','',
  ...rows.map((r,i)=>(i+1)+'. **'+r.name+'** · '+changes[r.delta]+'. '+r.detail+(r.before.length?' Показатели по порядку упоминания — '+r.before.join(' / ')+' → '+r.after.join(' / ')+'.':'')),
  '','В числах 1 означает наличие признака, 0 — отсутствие. Остальные числа обозначают количество совпадений. В проверке брокеров второй показатель означает наличие расчёта регионов.',
  '','Технический итог запуска сохранён отдельно в technical.json. Отсутствие итога означает незавершённый запуск.',''].join('\n');
 if(out){
  fs.mkdirSync(out,{recursive:true});
  fs.writeFileSync(path.join(out,'brochure.md'),md);
  fs.writeFileSync(path.join(out,'brochure.json'),JSON.stringify({baseline,regressions,rows},null,2));
 }
 console.log('Brochure alignment, 11 principles, baseline '+baseline+', regressions '+regressions.length);
 assert.equal(regressions.length,0,regressions.map(r=>r.name).join(', '));
}

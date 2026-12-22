let pdfModules;
async function savePlan(){
 const controls=Array.from(document.querySelectorAll('button[data-act="print"]'));
 controls.forEach(b=>b.disabled=true);
 try{
  if(!pdfModules)pdfModules=Promise.all(['pdf-lib.js','fonts.js'].map(url=>new Promise((resolve,reject)=>{
    const script=document.createElement('script');script.onload=resolve;script.onerror=reject;script.src=url;document.head.appendChild(script);
  })));
  await pdfModules;
  if(step===resultStep&&resultPlan?.ready)makePlan().save('Rational-Allocation-'+lang+'.pdf');
 }catch(error){
  pdfModules=null;
  modal(d.print,'<p>'+t('Загрузить PDF не удалось. Вы можете сохранить страницу через печать браузера.','The PDF did not download. You can save the page through browser printing.')+'</p><div class="actions">'+button('fallbackPrint',t('Печать','Print'),'primary','printer')+'</div>');
 }finally{controls.forEach(b=>b.disabled=false)}
}
function makePlan(){
 const p=new window.jspdf.jsPDF({unit:'pt',format:'a4',compress:true,putOnlyUsedFonts:true});
 for(const [w,sty] of [['400','normal'],['800','bold']]){
 p.addFileToVFS(w+'.ttf',window.pdfFonts[w]);p.addFont(w+'.ttf','Manrope',sty);
 }
 p.setProperties({title:$('.summary h1').textContent,author:'Rational Allocation'});
 const blue='#205aea',ink='#12294a',muted='#384e6f',pale='#edf4ff',line='#dae4f1';
 const width=511, left=42;let y,number=0;
 const set=(size,bold,color)=>p.setFont('Manrope',bold?'bold':'normal').setFontSize(size).setTextColor(color);
 const lineText=(s,x,y,sz=11,b=false,color=ink,align='left')=>{set(sz,b,color);p.text(String(s),x,y,{align})};
 const start=()=>{
 if(number++)p.addPage();
 p.setFillColor(blue);p.roundedRect(42,33,13,13,3,3,'F');
 lineText('Rational Allocation',63,44,13,true);
 lineText(t('План инвестора','Investor plan'),553,44,10,false,muted,'right');
 p.setDrawColor(line);p.line(42,60,553,60);p.line(42,791,553,791);
 lineText(d.disclaimer,left,811,8,false,muted);lineText(number,553,811,10,true,blue,'right');y=85;
 };
 const room=h=>{if(y+h>779)start()};
 const para=(s,size=11,bold=false,color=muted,after=7,indent=0)=>{
 set(size,bold,color);const lines=p.splitTextToSize(s.replace(/\s+/g,' ').trim(),width-indent-1);
 if(lines.length<=9)room(lines.length*size*1.37);
 for(const l of lines){room(size*1.37);lineText(l,left+indent,y,size,bold,color);y+=size*1.37}
 y+=after;
 };
 const title=s=>{room(84);y+=6;para(s,15,true,ink,6)};
 const row=(s,v)=>{
 room(24);set(10,true,ink);const w=p.getTextWidth(v);set(10,false,muted);
 if(p.getTextWidth(s)+w>width-18){para(s+'  ·  '+v,10,true,ink,6);return}
 lineText(s,left,y,10,false,muted);lineText(v,553,y,10,true,ink,'right');y+=19;
 };
 start();para($('.summary h1').textContent,22,true,ink,3);para($('.tags').textContent.replaceAll('　','  /  '),11,true,blue,16);
 const {b,h,m,r,ready,future}=resultPlan;
 title(t('Распределить ','Allocate ')+money(b.total));
 for(const [label,value] of bankRows(resultPlan))row(label,value);
 if(h.active){
  title(homeTitle(h));
  for(const [label,value] of homeData(h))row(label,value);
  para($('.homePlan .fineprint').textContent,9.5);
 }
 title(t('Доли портфеля','Target holdings'));
 for(const [name,values] of scores(r))para(name+' · '+riskText(values),10,true,ink);
 para($('.cashflow').textContent,11,true,blue,8);
 for(const plan of [m,future].filter(Boolean)){
  if(plan===future)title(moveTitle());
  for(const acc of plan.accounts){
   room(145);title(markets[acc.key].name+'  ·  '+percent(acc.weight)+'  ·  '+accountAmount(plan,acc));
   const a0=y;para(shield(acc),9.5,true,blue);p.link(left,a0-10,width,y-a0,{url:acc.protection.registry});
   for(const z of acc.rows){
    room(94);const f=z.fund;
    row(f.ticker+'   /   '+percent(z.weight),bankAmount(z.value,z.add));
    para(f.name+'  ·  '+routeDetail(z),9.5,false,muted,3);
    const from=y;para(t('Карточка фонда','Fund details'),9.5,true,blue);
    p.link(left,from-10,width,y-from,{url:z.url});
   }
  }
  for(const z of plan.hold)row(t('Оставить в банке','Keep in cash')+' · '+percent(z.weight),bankAmount(z.value,z.add));
  for(const note of substitutions(plan))para(note,9.5);
 }
 para($('#routes .fineprint').textContent,9.5);
 if(currentChart){
  const {paths,years,spendingYears,add,draw,principal,maximum,end}=currentChart;
  const purchase=currentChart.purchase;
  room(purchase?460:392);
  title(t('Как может измениться капитал','How your assets could change'));
  para(t('Стартовый капитал ','Starting amount ')+money(principal)+'  ·  '+t('Взнос в месяц ','Monthly savings ')+money(add)+'  ·  '+t('Лет до цели ','Years to goal ')+years+'. '+(purchase?'':t('Снятие в месяц ','Monthly withdrawals ')+money(draw)+'  ·  '+t('Лет выплат ','Withdrawal years ')+spendingYears+'.'),10.5);
  if(purchase)for(const [label,value] of purchaseRows(currentChart))row(label,value);
  const x=k=>left+66+433*k/end,base=y+153,pos=v=>base-140*v/maximum;
  for(let i=0;i<5;i++){
   const h=pos(i*maximum/4);
   p.setDrawColor(line);p.setLineWidth(.6);p.line(x(0),h,x(end),h);
   lineText(shortValue(i*maximum/4),x(0)-7,h+3,8.5,false,muted,'right');
  }
  for(let i=0;i<=Math.min(6,end);i++){
   const at=Math.round(end*i/Math.min(6,end));
   lineText(at,x(at),base+14,9,false,muted,'center');
  }
  if(years&&spendingYears){
   p.setDrawColor('#889bbe');p.line(x(years),base,x(years),pos(maximum));
   lineText(t('Цель','Goal'),x(years),pos(maximum)-5,8,true,blue,'center');
  }
  paths.forEach((s,j)=>{
   p.setDrawColor(chartColors[j]);p.setLineWidth(j===1?2:1.25);
   s.points.slice(1).forEach((v,i)=>p.line(x(i),pos(s.points[i]),x(i+1),pos(v)));
  });
  p.setLineWidth(.65);y=base+40;
  row(t('Годовая доходность','Annual return'),purchase?t('К покупке','At purchase'):t('К цели  /  В конце','At goal  /  Final'));
  paths.forEach((s,i)=>{
   lineText(chartKeys()[i]+'  ·  '+rateView(s.rate)+(s.rate!==s.after?' / '+rateView(s.after):''),left,y,10,true,chartColors[i]);
   lineText(purchase?money(wholeAvailable(s.points[end])):chartValue(s.points[years])+'  /  '+chartValue(s.points[end]),553,y,10,true,ink,'right');y+=19;
  });
  for(const msg of document.querySelectorAll('#projectionNote .shortage,#projectionNote .tweak'))para(msg.textContent,10,true,ink);
  para(chartDisclaimer(),10);
 }
 return p;
}

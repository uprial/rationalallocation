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
 p.setProperties({title:displayedPlan.title,author:'Rational Allocation'});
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
 start();para(displayedPlan.title,22,true,ink,3);para(displayedPlan.tags.replaceAll('　','  /  '),11,true,blue,16);
 const links=list=>{
  room(20);let x=left;
  for(const [url,label] of list){
   set(9.5,true,blue);const w=p.getTextWidth(label);
   if(x+w>left+width){y+=15;room(20);x=left}
   lineText(label,x,y,9.5,true,blue);p.link(x,y-10,w,13,{url});x+=w+18;
  }
  y+=19;
 };
 const view=displayedPlan;
 title(t('Распределить ','Allocate ')+money(resultPlan.b.total));
 for(const item of view.budget)row(...item);
 if(view.banks.length){
  para(t('Резервный счёт','Reserve account'),10,true,ink,4);
  for(const {name,url,proof} of view.banks){
   if(url)links([[url,name],...(proof?[[proof,t('Источник','Source')]]:[])]);else para(name,10,false,ink,4);
  }
 }
 if(view.housing){
  const home=view.housing;
  title(home.name);
  if(home.status)para(home.status,10,true,blue);
  for(const item of home.rows)row(...item);
  for(const note of home.notes){
   const fragment=document.createElement('template');fragment.innerHTML=note;
   para(fragment.content.textContent,9.5);
  }
 }
 title(t('Доли портфеля','Target holdings'));
 for(const [name,values] of view.scores)para(name+' · '+riskText(values),10,true,ink);
 for(const part of view.allocation)row(part.label,part.amount);
 para(view.cashflow,11,true,blue,8);
 function panelText(panel){
  room(110);title(panel.title);
  for(const entry of panel.rows)row(...entry);
  for(const note of panel.notes)para(note,9.5);
 }
 panelText(view.local);
 for(const section of view.routes){
  title(section.name);
  if(section.intro)para(section.intro);
  for(const acc of section.accounts){
   room(145);title(acc.name+'  ·  '+acc.weight+'  ·  '+acc.amount);
   const a0=y;para(shield(acc),9.5,true,blue);p.link(left,a0-10,width,y-a0,{url:acc.protection.registry});
   if(acc.coverage)para(acc.coverage,9.5);
   links(acc.links);
   for(const z of acc.rows){
    room(105);
    row(z.ticker+'   /   '+z.weight,z.initial+(z.monthly?' · '+z.monthly:''));
    para(z.name+'  ·  '+z.detail,9.5,false,muted,3);
    links(z.links);
   }
  }
  if(section.savingsLinks.length)links(section.savingsLinks);
  for(const item of section.cash)row(...item);
  for(const note of section.notes)para(note,9.5);
 }
 para(view.routes[0].terms,9.5);
 if(currentChart){
  const {paths,years,spendingYears,add,draw,principal,maximum,end}=currentChart;
  const purchase=currentChart.purchase;
  room(purchase?460:392);
  title(chartTitle());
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
  row(t('Начальные ставки до расходов','Initial gross rates'),purchase?t('К покупке','At purchase'):t('К цели  /  В конце','At goal  /  Final'));
  paths.forEach((s,i)=>{
   lineText(scenarioLabel(s,i),left,y,10,true,chartColors[i]);
   lineText(purchase?money(wholeAvailable(s.points[end])):chartValue(s.points[years])+'  /  '+chartValue(s.points[end]),553,y,10,true,ink,'right');y+=19;
  });
  for(const msg of currentChart.notices)para(msg,10,true,ink);
  para(chartDisclaimer(),10);
  for(const panel of actionRows(currentChart))panelText(panel);
  const net=netSummary(currentChart);
  title(net.fee);row(net.periods[0],net.periods.slice(1).join('  /  '));
  for(const [label,one,all] of net.costsRows)row(label,one+'  /  '+all);
  for(const note of net.notes)para(note,9.5);
  title(net.title);para(net.hint,10);
  for(const [label,...weights] of net.schedule)row(label,riskText(weights));
 }
 return p;
}

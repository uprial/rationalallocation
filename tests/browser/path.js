(v)=>{
 const get=q=>document.querySelector(q),all=q=>Array.from(document.querySelectorAll(q));
 const field=k=>get('[name="'+k+'"]');
 const fire=(el,event)=>el.dispatchEvent(new Event(event,{bubbles:true}));
 function set(k,value){
  let x=field(k);
  if(!x)throw Error('Missing '+k+' / '+get('#heading')?.textContent);
  if(x.type==='radio')get('[name="'+k+'"][value="'+value+'"]').click();
  else if(x.type==='checkbox'){if(Boolean(x.checked)!==Boolean(value))x.click()}
  else{x.value=String(value);if(x.value!==String(value))throw Error(k+' = '+value);fire(x,x.tagName==='SELECT'?'change':'input')}
 }
 function pick(k,val){
  if(v.keyboard){
   const f=get('#search-'+k);f.value=val;fire(f,'input');
   f.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true}));
   if(field(k).value!==val)throw Error(k+' did not resolve '+val);
  }else set(k,val);
 }
 const act=k=>get('[data-act="'+k+'"]').click();
 const view=()=>({
  stop:get('#stop:not([hidden]),.halted')?.innerText||'',
  orders:all('#routes .order').map(e=>[e.dataset.company,e.dataset.instrument,e.innerText]),
  mix:all('#scores tbody tr:last-child td').map(el=>parseFloat(el.textContent.replace(',','.'))),
  future:all('#future .order').map(e=>[e.dataset.company,e.dataset.instrument]),
  links:all('main a').map(x=>x.href),
  title:get('#heading')?.innerText,
  text:get('main').textContent,invalid:all('main a').some(x=>!x.href.startsWith('https://')),
  overflow:document.documentElement.scrollWidth>innerWidth,
  pdf:!!get('[data-act=print]')
 });
 if(get('[data-act=reset]')){act('reset');act('confirmReset')}
 if(v.lang)setLang(v.lang);
 function setLang(x){const sel=get('#lang');sel.value=x;fire(sel,'change')}
 pick('country',v.country);if(v.living)pick('living',v.living);
 v.citizens.forEach((c,i)=>{if(i)act('more');pick('citizen'+i,c)});
 if(field('permit')&&v.permit)set('permit',v.permit);
 if(field('noETF'))throw Error('R84: availability must come from the broker');
 for(const k of ['us','restricted'])if(v[k])set(k,true);
 const next=()=>{
  const btn=get('button[type=submit]');
  if(btn.disabled){
   if(!get('#stop:not([hidden])'))throw Error('No message');
   const h=get('#heading');get('form').requestSubmit();
   if(h!==get('#heading'))throw Error('Stop bypassed');
   return false;
  }
  btn.click();
  if(get('#error')?.innerText)throw Error(get('#error').innerText);
  return true;
 };
 if(!next())return view();
 if(v.moving){set('moving',true);pick('future',v.future);if(field('futurePermit')&&v.futurePermit)set('futurePermit',v.futurePermit);set('moveDate',v.moveDate)}
 if(v.destination&&field('destination').value!==v.destination)pick('destination',v.destination);
 if(v.currency&&field('currency').value!==v.currency)set('currency',v.currency);
 if(!next())return view();
 set('income',v.income);next();
 if(field('debt')||field('existing'))throw Error('R84: debt entered twice');
 for(const k of ['capital','net','expense'])if(v[k]!=null)set(k,v[k]);
 if(!next())return view();
 set('housing',v.housing);
 if(v.housing===1){set('homeValue',v.homeValue);if(v.outstanding){set('outstanding',v.outstanding);for(const field of ['oldRate','oldTerm'])if(v[field]!=null)set(field,v[field])}}
 if(v.housing>=2){
  if(v.houseCountry)pick('houseCountry',v.houseCountry);
  for(const k of ['price','cost','down','rate','term','existing'])if(v[k]!=null)set(k,v[k]);
 }
 if(!next())return view();
 set('goal',v.duration?0:1);set('until',v.until);
 if(v.duration){set('duration',v.duration);set('draw',v.draw)}
 else set('purchase',v.purchase);
 if(!next())return view();
 for(const fields of [['holding','experience'],['bond','reaction'],['flight','tip','smooth'],['range'],['knowledge','appetite','owned'],['stock25','band']]){
  if(get('.result,.halted'))break;
  for(const k of fields)set(k,v[k]);
  if(!next())return view();
 }
 // Reproduce a mutual-only account with the actual result controls. No test hooks in the site.
 if(v.exclude_funds&&get('#routes')){
  const k=v.country==='US'?'FID':'SWED';
  get('[data-only="'+k+'"]').click();
  for(let i=0;i<20;i++){
   const btn=all('[data-pair]:checked').find(b=>!['SWEM','SWGL','SWB','FSKAX','FTIHX','FXNAX'].includes(b.dataset.pair.split('-')[1]));
   if(!btn)break;
   btn.click();
  }
 }
 return view();
}

// Progressive enhancement of native country controls. The form only consumes ISO codes.
const searchAliases={GB:'UK Britain United Kingdom England Британия Великобритания Англия',US:'US USA United States of America США Штаты Америка Соединенные Штаты',RU:'РФ Россия Россия Russian Federation RUS',BY:'РБ Беларусь Белоруссия BLR',DE:'DEU Deutschland Германия ФРГ',LT:'LTU Lietuva Литва',UA:'UKR Україна',NL:'Holland Голландия',ES:'España ESP',AE:'ОАЭ АОЭ UAE Emirates Эмираты Dubai Дубай',CZ:'Czech Republic Česko',CA:'CAN',AU:'AUS',NZ:'NZL',FR:'FRA',CH:'CHE Schweiz Suisse',TR:'Turkey Турция',CY:'Cyprus Кипр'};
const normalizeCountry=s=>String(s||'').trim().toLowerCase().replaceAll('ё','е').normalize('NFD').replace(/\p{M}/gu,'');
const lookupName=new Map();
function countryWords(code){
 if(!code||code==='MULTI')return '';
 if(!lookupName.has(code)){
  const s=['ru','en'].map(l=>new Intl.DisplayNames(l,{type:'region'}).of(code));
  lookupName.set(code,normalizeCountry([code,...s,searchAliases[code]||''].join(' ')));
 }
 return lookupName.get(code);
}
function countryScore(item,query){
 if(!query)return 1;
 const q=normalizeCountry(query);
 const title=normalizeCountry(item.label),words=countryWords(item.value);
 if(q===normalizeCountry(item.value)||q===title||(q==='uk'&&item.value==='GB'))return 0;
 if(title.startsWith(q))return 1;
 if(words.split(' ').includes(q))return 2;
 if(words.includes(q)||title.includes(q))return 3;
 return -1;
}
let openCountry;
function closeCountry(){openCountry?.close()}
// Keep uncommitted text on the current form when sibling controls redraw.
// Deleting a passport shifts the following indices but must never copy it to another row.
function countryDrafts(removed=-1){
 const drafts=new Map();
 for(const el of document.querySelectorAll('[data-search][aria-invalid=true]')){
  let key=el.dataset.search;
  if(removed>=0&&key.startsWith('citizen')){
   const n=Number(key.slice(7));
   if(n===removed)continue;
   if(n>removed)key='citizen'+(n-1);
  }
  drafts.set(key,el.value);
 }
 return drafts;
}
function setupCountries(drafts=new Map()){
 for(const sel of document.querySelectorAll('.question select:not([data-enhanced])')){
  if(!/^(country|living|future|destination|houseCountry|citizen\d+)$/.test(sel.name))continue;
  const wrap=sel.parentNode,label=wrap.parentNode.querySelector('span'),field=document.createElement('input');
  const id='results-'+sel.name;
  field.type='text';field.autocomplete='off';field.spellcheck=false;field.dataset.search=sel.name;
  field.id='search-'+sel.name;field.setAttribute('role','combobox');
  field.setAttribute('aria-label',label.textContent);field.setAttribute('aria-expanded','false');
  field.setAttribute('aria-controls',id);field.setAttribute('aria-autocomplete','list');
  field.placeholder=sel.required?t('Введите название или код страны','Type a country or code'):sel.options[0].text;
  field.setAttribute('aria-required',String(sel.required));
  wrap.parentNode.htmlFor=field.id;
  sel.dataset.enhanced='1';sel.hidden=true;
  wrap.insertBefore(field,sel);
  const items=Array.from(sel.options,x=>({value:x.value,label:x.text,option:x}));
  const popup=document.createElement('div');popup.id=id;popup.className='countryList';popup.setAttribute('role','listbox');
  popup.setAttribute('aria-label',label.textContent);
  let rows=[],at=-1,editingText=false;
  function sync(){
   field.value=sel.value?sel.selectedOptions[0].text:'';
   field.removeAttribute('aria-invalid');editingText=false;
  }
  function position(){
   if(!field.isConnected){close();return}
   const r=field.getBoundingClientRect();
   const h=window.visualViewport?.height||innerHeight;
   const above=r.bottom>h-185&&r.top>h-r.bottom;
   const height=Math.min(275,Math.max(108,(above?r.top:h-r.bottom)-16));
   Object.assign(popup.style,{left:r.left+'px',width:r.width+'px',maxHeight:height+'px',top:above?Math.max(4,r.top-Math.min(height,popup.scrollHeight+2)-5)+'px':r.bottom+5+'px'});
  }
  function highlight(index){
   at=index;
   popup.querySelector('[aria-selected=true]')?.setAttribute('aria-selected','false');
   const node=popup.children[index];
   if(node&&rows.length){
    node.setAttribute('aria-selected','true');field.setAttribute('aria-activedescendant',node.id);
    node.scrollIntoView({block:'nearest'});
   }else field.removeAttribute('aria-activedescendant');
  }
  function show(query=''){
   if(openCountry?.field!==field)closeCountry();
   openCountry={field,close};
   rows=items.filter(i=>!i.option.disabled).map(i=>({...i,score:countryScore(i,query)})).filter(i=>i.score>=0).sort((a,b)=>a.score-b.score);
   popup.innerHTML=rows.length?rows.map((row,i)=>`<div role="option" aria-selected="false" id="${id}-${i}" data-index="${i}"><span>${textSafe(row.label)}</span><small>${row.value.length===2?row.value:''}</small></div>`).join(''):'<p>'+t('Нет совпадений.','No matches.')+'</p>';
   if(!popup.isConnected)document.body.appendChild(popup);
   field.setAttribute('aria-expanded','true');position();popup.scrollTop=0;
   highlight(rows.length&&query?0:rows.findIndex(i=>i.value===sel.value&&sel.value!==''));
   window.addEventListener('scroll',position);window.addEventListener('resize',position);
   window.visualViewport?.addEventListener('resize',position);
  }
  function close(){
   if(openCountry?.field===field)openCountry=null;
   popup.remove();field.setAttribute('aria-expanded','false');field.removeAttribute('aria-activedescendant');
   window.removeEventListener('scroll',position);window.removeEventListener('resize',position);
   window.visualViewport?.removeEventListener('resize',position);
  }
  function choose(row){
   if(!row||row.option.disabled)return;
   const changed=sel.value!==row.value;
   sel.value=row.value;sync();close();
   if(changed)sel.dispatchEvent(new Event('change',{bubbles:true}));
  }
  sync();
  if(drafts.has(sel.name)){
   field.value=drafts.get(sel.name);
   editingText=true;
   field.setAttribute('aria-invalid','true');
  }
  field.addEventListener('focus',()=>{field.select();show(editingText?field.value:'')});
  field.addEventListener('click',()=>{if(!editingText)field.select();if(!popup.isConnected){show(editingText?field.value:'')}});
  field.addEventListener('input',()=>{
   editingText=true;field.removeAttribute('aria-invalid');show(field.value.trim());
  });
  field.addEventListener('change',e=>e.stopPropagation());
  field.addEventListener('keydown',e=>{
   if(e.isComposing)return;
   if(e.key==='Escape'){e.preventDefault();sync();close();return}
   if(['ArrowDown','ArrowUp'].includes(e.key)){
    e.preventDefault();if(!popup.isConnected)show();
    if(rows.length)highlight(at<0?(e.key==='ArrowDown'?0:rows.length-1):(at+(e.key==='ArrowDown'?1:-1)+rows.length)%rows.length);
   }
   if(e.key==='Enter'&&popup.isConnected){e.preventDefault();if(at>=0)choose(rows[at]);else field.setAttribute('aria-invalid','true')}
  });
  popup.addEventListener('mousedown',e=>e.preventDefault());
  popup.addEventListener('click',e=>{const node=e.target.closest('[data-index]');if(node)choose(rows[+node.dataset.index])});
  field.addEventListener('blur',()=>{
   if(editingText){
    if(!field.value.trim()&&!sel.required)choose(items[0]);
    else if(field.value.trim()&&rows.length&&(rows.length===1||rows[0].score===0))choose(rows[0]);
    else {field.setAttribute('aria-invalid','true');close()}
   }else close();
  });
  sel.addEventListener('change',sync);
 }
}

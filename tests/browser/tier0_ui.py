"""Independent browser comparison for Tier 0. No data are collected from visitors."""
import json,os,shutil,sys,re
from hashlib import sha256
import fitz
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
from fixture import install_fixture, target, launch, language, load_form
root=Path(__file__).parent
gold=json.loads((root.parent/'fixtures'/'tier0.json').read_text())
copy=gold['brochure']
out=Path(os.environ['QA_OUT']) if os.environ.get('QA_OUT') else None
if out:out.mkdir(exist_ok=True,parents=True)
host=target()
engine=sys.argv[1] if len(sys.argv)>1 else 'chromium'
def fit(pg,label):
 pg.evaluate("document.fonts.ready")
 assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth'),(label,pg.viewport_size)
def capture(pg,label):
 if out and engine=='chromium':
  pg.screenshot(path=out/('tier0-'+label+'.png'),full_page=True)

# Контроль справки отдельно от эталона тир-0. Отступы и переносы не влияют.
# При редактировании сначала сверить новый текст с правилами и примерами в policy.cjs.
help_copy={
 'ru':('e54c79c3ac67de182bf651edaff3ed2665b69dacb347ce8572cf0c226f94f0e7','4d6ebe18ba2cc26026e77d6e9b25eec8ad7f7983f82e0772fc71f468d9aca476'),
 'en':('81d50ddd24af3d691f17f0681dbd6e270580f7247918f1fc2634ce7894bf2839','4f7bd60ca019b204756cf3cae23135b22657073442c67ec25f7cafd71021470d'),
}
def help_text(text,limit,label):
 words=re.findall(r'[^\W\d_]+|\d+(?:[.,]\d+)?',text)
 assert 0<len(words)<=limit,(label,len(words),limit)
 return len(words),sha256(''.join(text.split()).encode()).hexdigest()

def check_help(dialog,details,lang,closed):
 # Считаем заголовок, шаги, подписи ссылок, числа и примечание об ответах.
 short,d1=help_text(closed,100,'visible')
 full,d2=help_text(dialog.inner_text(),400,'expanded')
 extra,_=help_text(details.inner_text(),400,'methodology')
 summary,_=help_text(details.locator('summary').inner_text(),100,'summary')
 assert full>short and full-short==extra-summary,(short,full,extra)
 assert dialog.locator('.howSteps > li:visible').count()==3
 assert details.locator('h3:visible').count()==5
 links=details.locator('a:visible')
 hosts=['investor.vanguard.com','www.schwab.com','docs.google.com','rationalanswer.club',
        'www.sipc.org','finance.ec.europa.eu','www.fscs.org.uk','www.cipf.ca']
 hrefs=links.evaluate_all('(links)=>links.map(a=>a.getAttribute("href"))')
 assert all(urlparse(url).scheme=='https' for url in hrefs)
 assert [urlparse(url).hostname for url in hrefs]==hosts,hrefs
 assert (d1,d2)==help_copy[lang],('Changed help text',lang,d1,d2)
 print('Help',lang,'visible',short,'details',extra,'expanded',full,flush=True)

def method(pg,lang,w):
 links=pg.locator('#nav [data-act=how],#nav [data-act=method],#nav a.brochure-link')
 assert links.count()==2 and not pg.locator('[data-act=method]').count()
 assert links.evaluate_all('''xs=>xs.every((e,i)=>{
   const r=e.getBoundingClientRect();
   return r.top>=0 && r.bottom<=innerHeight && r.left>=0 && r.right<=innerWidth+0.5 &&
     r.width>0 && r.height>=40 && getComputedStyle(e).visibility==='visible' &&
     e.contains(document.elementFromPoint(r.left+r.width/2,r.top+r.height/2)) &&
     xs.every((n,j)=>i===j||r.right<=n.getBoundingClientRect().left+0.5||r.left>=n.getBoundingClientRect().right-0.5)
 })'''),(w,lang,'navigation')
 assert not pg.locator('footer .brochure-link,[data-act=menu]').count()
 pg.locator('#nav [data-act=how]').click()
 assert pg.locator('dialog[open] .modalBody').is_visible()
 body=pg.locator('dialog[open] .modalBody')
 lead=body.locator(':scope > :first-child')
 assert lead.get_attribute('data-tier')=='0' and lead.is_visible()
 assert lead.inner_text()==gold['methodology'][lang]
 assert body.inner_text().startswith(gold['methodology'][lang])
 details=body.locator('details.methodology')
 assert not details.evaluate('d=>d.open') and body.locator('.howSteps').is_visible()
 assert body.evaluate('b=>b.parentNode.scrollTop===0')
 assert lead.evaluate('el=>el.getBoundingClientRect().top>=0 && el.getBoundingClientRect().bottom<=innerHeight')
 dialog=pg.locator('dialog[open]')
 closed=dialog.inner_text()
 if w==390 and lang=='ru':capture(pg,'overview')
 details.locator('summary').click()
 assert details.evaluate('d=>d.open') and details.locator('h3').first.is_visible()
 assert details.locator('h3').first.inner_text()=='Vanguard + Charles Schwab'
 assert body.locator('a').first.get_attribute('href').startswith('https://investor.vanguard.com/')
 assert 'schwab' in body.locator('a').nth(1).get_attribute('href').lower()
 assert body.evaluate('b=>b.scrollWidth<=b.clientWidth')
 check_help(dialog,details,lang,closed)
 if w==390 and lang=='ru':capture(pg,'method')
 details.locator('summary').click()
 assert lead.is_visible() and not details.evaluate('d=>d.open')
 assert dialog.inner_text()==closed
 pg.locator('dialog[open] [data-act=close]').click()
def page_copy(pg):
 a=pg.locator('article[data-tier="0"]')
 assert a.is_visible()
 plain=lambda s:' '.join(s.split())
 assert plain(a.locator('.edition').inner_text())==copy['title']
 assert a.locator('h1').inner_text()==copy['question']
 assert a.locator('ol > li').all_inner_texts()==copy['points']
 assert a.locator('ol').evaluate('el=>el.start===1 && !el.reversed && getComputedStyle(el).listStyleType==="decimal"')
 assert a.locator('ul > li').all_inner_texts()==copy['warning']
 assert a.locator('table tr').evaluate_all('(rs)=>rs.map(r=>Array.from(r.cells,c=>c.innerText))')==copy['table']
 assert a.locator('address > *').all_inner_texts()==copy['credit']
 assert copy['credit']==['Ilya Roslyakov'] and not a.locator('address a').count()
 assert not re.search(r'mailto:|@|telegram|t\.me/',pg.content(),re.I)
 assert plain(a.inner_text())==plain(' '.join([copy['title'],copy['question'],*copy['points'],*copy['warning'],*sum(copy['table'],[]),*copy['credit']]))
 assert a.locator('h1,li,th,td,address > *').evaluate_all('''xs=>xs.every(x=>x.getClientRects().length && getComputedStyle(x).visibility==="visible" && x.clientWidth+1>=x.scrollWidth)''')
 # A narrow screen must not split a single Russian word in the asset column.
 intact=a.locator('tbody th').evaluate_all(r'''cells=>cells.every(cell=>{
  const t=cell.firstChild;
  return Array.from(t.textContent.matchAll(/\S+/gu),m=>{
   const range=document.createRange();range.setStart(t,m.index);range.setEnd(t,m.index+m[0].length);
   const lines=Array.from(range.getClientRects()).map(rect=>Math.round(rect.top));
   return new Set(lines).size===1;
  }).every(Boolean)
 })''')
 assert intact,('R46 split table label',pg.viewport_size)
 assert pg.locator('.source a').get_attribute('href')==gold['post']
 assert not pg.locator('.formats a,.print-copy,img:not([src="mark.svg"])').count()
 assert not pg.evaluate(r'''performance.getEntriesByType("resource").some(r=>/\.(?:jpg|jpeg|webp|png|avif)(?:$|[?#])/i.test(r.name))''')
 assert pg.locator('nav .to-form').evaluate('(a)=>new URL(a.href).pathname')=='/'
def scenario(w,lang):
 ctx=b.new_context(viewport={'width':w,'height':845},has_touch=w<=430,is_mobile=w<=430 and engine!='firefox')
 install_fixture(ctx)
 ctx.set_default_timeout(12000 if os.environ.get('SITE') else 4500)
 js=[]
 ctx.on('weberror',lambda e:js.append(str(e.error)))
 pg=ctx.new_page();load_form(pg,host)
 language(pg,lang)
 # The first question must show the full placeholder even at two-column breakpoints.
 pg.evaluate('document.fonts.ready')
 assert pg.locator('.question input[data-search]').evaluate_all('''inputs=>inputs.length>0&&inputs.every(x=>{
  const style=getComputedStyle(x),ctx=document.createElement('canvas').getContext('2d');
  ctx.font=[style.fontWeight,style.fontSize,style.fontFamily].join(' ');
  return ctx.measureText(x.placeholder).width<=x.clientWidth-parseFloat(style.paddingLeft)-parseFloat(style.paddingRight)+1;
 })'''),(w,lang,'country placeholder clipped')
 pg.locator('#search-country').fill('LT');pg.locator('#search-country').press('Enter')
 assert pg.locator('[name=country]').input_value()=='LT'
 method(pg,lang,w)
 fit(pg,'main')
 assert not pg.evaluate(r'''performance.getEntriesByType("resource").some(r=>/\.(?:jpg|jpeg|webp|png|avif)(?:$|[?#])/i.test(r.name))''')
 link=pg.locator('#nav a.brochure-link')
 assert link.is_visible() and link.get_attribute('href')=='brochure.html'
 assert link.inner_text()==('Брошюра' if lang=='ru' else 'Brochure (RU)')
 assert link.get_attribute('target')=='_blank' and 'noopener' in link.get_attribute('rel')
 if w==390:capture(pg,'navigation')
 with ctx.expect_page() as popup:link.click()
 sheet=popup.value;sheet.wait_for_load_state('load')
 assert urlparse(sheet.url).path.rstrip('/') in ['/brochure','/brochure.html']
 fit(sheet,'brochure');page_copy(sheet)
 if w in [320,390,1280]:capture(sheet,str(w))
 sheet.evaluate('window.print=()=>window.printRequested=true')
 sheet.locator('#print').click();assert sheet.evaluate('window.printRequested')
 if w in [390,1280]:
  sheet.emulate_media(media='print')
  assert sheet.locator('.sheet').is_visible() and not sheet.locator('.tools').is_visible()
  page_copy(sheet)
  if engine=='chromium':
   pdf=sheet.pdf(prefer_css_page_size=True,print_background=True)
   if out:(out/('tier0-print-'+str(w)+'.pdf')).write_bytes(pdf)
   with fitz.open(stream=pdf,filetype='pdf') as doc:
    assert len(doc)==1,('expected single A4 page',w,len(doc))
    page=doc[0]
    assert abs(page.rect.width-842)<2 and abs(page.rect.height-595)<2
    chars=lambda x:''.join(x.split())
    text=chars(page.get_text())
    for line in [copy['title'],copy['question'],*copy['points'],*copy['warning'],*sum(copy['table'],[]),*copy['credit']]:
     assert chars(line) in text,('missing printed text',line)
    assert not re.search(r'@|mailto:|t\.me/|telegram',text,re.I) and not page.get_links()
    assert not page.get_images(), 'print must use live text, not the poster'
    assert all(x>0 and y>0 and r<page.rect.width and b<page.rect.height for x,y,r,b,*_ in page.get_text('words'))
 sheet.close()
 assert pg.locator('[name=country]').input_value()=='LT'
 assert not js,js
 ctx.close()
 print(engine,lang,w,'T0.1 + T0.2 OK',flush=True)
 return [w,lang]
with sync_playwright() as pw:
 b=launch(pw,engine)
 sizes=[(1280,'ru'),(320,'en'),(320,'ru'),(390,'ru'),(521,'ru'),(768,'en'),(1440,'en')] if engine=='chromium' else [(320,'ru'),(390,'ru'),(1280,'ru'),(768,'en')]
 try:result=[scenario(w,l) for w,l in sizes]
 finally:b.close()
if out:(out/('tier0-'+engine+'.json')).write_text(json.dumps(result))

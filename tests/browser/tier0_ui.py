"""Independent browser comparison for Tier 0. No data are collected from visitors."""
import json,os,shutil,sys,re
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
from fixture import install_fixture
root=Path(__file__).parent
gold=json.loads((root.parent/'fixtures'/'tier0.json').read_text())
copy=gold['brochure']
out=Path(os.environ['QA_OUT']) if os.environ.get('QA_OUT') else None
if out:out.mkdir(exist_ok=True,parents=True)
host=os.environ.get('SITE','http://127.0.0.1:3198/')
if not os.environ.get('SITE'):os.environ['RA_FIXTURE']='1'
else:os.environ.pop('RA_FIXTURE',None)
engine=sys.argv[1] if len(sys.argv)>1 else 'chromium'
def fit(pg,label):
 pg.evaluate("document.fonts.ready")
 assert pg.evaluate('document.documentElement.scrollWidth <= innerWidth'),(label,pg.viewport_size)
def capture(pg,label):
 if out and engine=='chromium':
  pg.screenshot(path=out/('tier0-'+label+'.png'),full_page=True)
def method(pg,lang,w):
 if pg.locator('#nav .mobile').is_visible():pg.locator('#nav .mobile').click()
 pg.locator('[data-act=method]:visible').first.click()
 body=pg.locator('dialog[open] .modalBody')
 lead=body.locator(':scope > :first-child')
 assert lead.get_attribute('data-tier')=='0' and lead.is_visible()
 assert lead.inner_text()==gold['methodology'][lang]
 assert body.inner_text().startswith(gold['methodology'][lang])
 assert body.locator('h3').first.inner_text()=='Vanguard + Charles Schwab'
 assert body.locator('a').first.get_attribute('href').startswith('https://investor.vanguard.com/')
 assert 'schwab' in body.locator('a').nth(1).get_attribute('href').lower()
 assert body.evaluate('b=>b.scrollWidth<=b.clientWidth && b.parentNode.scrollTop===0')
 assert lead.evaluate('el=>el.getBoundingClientRect().top>=0 && el.getBoundingClientRect().bottom<=innerHeight')
 if w==390 and lang=='ru':capture(pg,'method')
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
 assert a.locator('address a').first.get_attribute('href')=='mailto:'+copy['credit'][1]
 assert a.locator('address a').last.get_attribute('href')=='https://t.me/iroslyakov'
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
 assert pg.locator('.formats a').evaluate_all('(xs)=>xs.map(x=>x.getAttribute("href"))')==[x['file'] for x in gold['originals']]
 assert pg.locator('.print-copy').evaluate('el=>el.complete && el.naturalWidth===1800 && !el.getClientRects().length')
 assert pg.locator('nav .to-form').evaluate('(a)=>new URL(a.href).pathname')=='/'
def scenario(w,lang):
 ctx=b.new_context(viewport={'width':w,'height':845},has_touch=w<=430,is_mobile=w<=430 and engine!='firefox')
 install_fixture(ctx)
 ctx.set_default_timeout(12000 if os.environ.get('SITE') else 4500)
 js=[]
 ctx.on('weberror',lambda e:js.append(str(e.error)))
 pg=ctx.new_page();pg.goto(host)
 pg.select_option('#lang',lang.upper())
 pg.locator('#search-country').fill('LT');pg.locator('#search-country').press('Enter')
 assert pg.locator('[name=country]').input_value()=='LT'
 method(pg,lang,w)
 fit(pg,'main')
 link=pg.locator('footer a.brochure-link')
 assert link.is_visible() and link.get_attribute('href')=='brochure.html'
 assert link.inner_text()==('Брошюра' if lang=='ru' else 'Brochure (RU)')
 assert link.get_attribute('target')=='_blank' and 'noopener' in link.get_attribute('rel')
 if w==390:capture(pg,'footer')
 with ctx.expect_page() as popup:link.click()
 sheet=popup.value;sheet.wait_for_load_state('load')
 assert urlparse(sheet.url).path.rstrip('/') in ['/brochure','/brochure.html']
 fit(sheet,'brochure');page_copy(sheet)
 if w in [320,390,1280]:capture(sheet,str(w))
 sheet.evaluate('window.print=()=>window.printRequested=true')
 sheet.locator('#print').click();assert sheet.evaluate('window.printRequested')
 if engine=='chromium' and w==1280:
  sheet.emulate_media(media='print')
  assert sheet.locator('.print-copy').is_visible() and not sheet.locator('.sheet').is_visible()
  pdf=sheet.pdf(prefer_css_page_size=True,print_background=True)
  assert len(re.findall(rb'/Type\s*/Page\b',pdf))==1 and len(pdf)>60000
  if out:(out/'tier0-print.pdf').write_bytes(pdf)
 sheet.close()
 assert pg.locator('[name=country]').input_value()=='LT'
 assert not js,js
 ctx.close()
 print(engine,lang,w,'T0.1 + T0.2 OK',flush=True)
 return [w,lang]
with sync_playwright() as pw:
 options={}
 if engine in ['chromium','chrome','edge']:
  options['executable_path']=os.environ.get(engine.upper()) or shutil.which('chromium')
 if engine=='firefox' and os.environ.get('QA_FIREFOX'):options['executable_path']=os.environ['QA_FIREFOX']
 b=getattr(pw,'chromium' if engine in ['edge','chrome'] else engine).launch(**options)
 sizes=[(1280,'ru'),(320,'ru'),(390,'ru'),(768,'en'),(1440,'en')] if engine=='chromium' else [(390,'ru'),(1280,'ru'),(768,'en')]
 try:result=[scenario(w,l) for w,l in sizes]
 finally:b.close()
if out:(out/('tier0-'+engine+'.json')).write_text(json.dumps(result))

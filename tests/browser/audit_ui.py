"""Reproduce edits and resets on the actual form. Run against a local checkout or a published domain."""
from pathlib import Path
import os,json,shutil,tempfile,traceback
from playwright.sync_api import sync_playwright
from rendered import profile,fill_form,clean
from fixture import install_fixture, target, launch, load_form
host=target()
out={}
housing=profile('DE','DE','EUR',housing=3,price=100000,down=20,rate='4,125',term=25,cost='0,049',houseCountry='DE',draw=1700)
def click(sel):pg.locator(sel).first.evaluate('x=>x.click()')
def act(name):click('[data-act="'+name+'"]')
def edit(n):act('edit');act('goto'+str(n))
def fill(k,n):pg.locator('[name="'+k+'"]').fill(str(n))
def setup(v):
 z=fill_form(pg,v)
 assert z['orders'] and not z['stop'],z['stop']
 clean(z['text'])
def submit():click('button[type=submit]')
def precise(lang):
 setup({**housing,'lang':lang})
 tokens=['4.125%','6.125%','0.049%'] if lang=='EN' else ['4,125%','6,125%','0,049%']
 def verify(text):
  for token in tokens:assert token in text,token
 verify(pg.locator('.homePlan').inner_text())
 try:import fitz
 except ImportError:
  print('PDF extraction requires PyMuPDF');return
 with tempfile.TemporaryDirectory() as work:
  with pg.expect_download() as dl:act('print')
  filename=Path(work)/'plan.pdf'
  dl.value.save_as(filename)
  with fitz.open(filename) as doc:verify(''.join(p.get_text() for p in doc))
def banks():
 for c,expected in [('LT',['Swedbank','Luminor']),('DE',['Comdirect','ING'])]:
  setup(profile(c,c))
  links=pg.locator('#totalDetails a').evaluate_all("ls=>ls.map(x=>[x.textContent.trim(),x.href])")
  assert [name for name,url in links if name in expected]==expected,links
  with tempfile.TemporaryDirectory() as work:
   import fitz
   with pg.expect_download() as dl:act('print')
   filename=Path(work)/'plan.pdf'
   dl.value.save_as(filename)
   with fitz.open(filename) as doc:
    text=''.join(p.get_text() for p in doc)
    urls=[link.get('uri') for p in doc for link in p.get_links()]
    for name,url in links:
     if name in expected:assert name in text and url in urls,(c,name,url,urls)
def changed_currency():
 setup(housing);edit(2)
 pg.select_option('[name=currency]','USD');submit()
 for name,num in [('net',3000),('expense',1000),('capital',95000)]:
  assert pg.locator('[name='+name+']').input_value()==''
  fill(name,num)
 submit()
 assert pg.locator('[name=price]').count(),'housing price silently discarded'
 assert not pg.locator('[name=price]').input_value()
 fill('price',120000);submit()
 assert pg.locator('[name=draw]').count(),'custom withdrawal silently replaced'
 fill('draw',2100);submit()
 text=''.join(pg.locator('.homePlan').inner_text().split())
 assert '120000USD' in text and 'EUR' not in text
 assert '2100USD' in ''.join(pg.locator('#simulation').inner_text().split())
def reset_edit():
 setup(housing);edit(1);click('[name=restricted]')
 assert pg.locator('#stop').is_visible()
 act('reset');act('confirmReset')
 assert not pg.locator('[data-act=cancelEdit]').count(),'reset kept stale edit mode'
 assert not pg.locator('[name=country]').input_value()
 setup(profile('LT','BY'))
def early():
 click('[name=restricted]')
 assert pg.locator('#stop').is_visible() and pg.locator('button[type=submit]').is_disabled()
 click('[name=restricted]')
 assert pg.locator('#stop').is_hidden() and pg.locator('button[type=submit]').is_enabled()
def mutual():
 for v,keys in [(profile('US','US','USD',exclude_funds=True),['FID','IB','SCH','VBS']),(profile('LT','BY',exclude_funds=True),['LY','SWED','T212'])]:
  setup(v)
  shown=pg.locator('[data-broker]').evaluate_all('xs=>xs.map(x=>x.dataset.broker).sort()')
  assert shown==keys,shown
  codes=pg.locator('#routes .order').evaluate_all('xs=>xs.map(x=>x.dataset.instrument).sort()')
  assert codes==(['FSKAX','FTIHX','FXNAX'] if v['country']=='US' else ['SWB','SWEM','SWGL']),codes
def no_credit():
 setup({**housing,'net':1000,'capital':190000})
 text=pg.locator('.homePlan').inner_text()
 assert 'Кредит на' not in text and 'Платёж при' not in text and 'Хватает своих денег' in text
def tiny():
 for v in [profile('DE','DE',net=1000,capital=3003),profile('DE','DE',net=1003,capital=3000)]:
  setup(v)
  assert sorted(pg.locator('#routes .order').evaluate_all('xs=>xs.map(x=>x.dataset.instrument)'))==['EUNA','VWCE']
def substitute():
 setup(profile('US','US','USD',capital=9500,destination='FR'))
 for key in ['IB','FID','SCH']:click('[data-broker="'+key+'"]')
 click('[data-pair="VBS-VT"]')
 orders=pg.locator('#routes .order').evaluate_all('xs=>xs.map(x=>x.dataset.instrument).sort()')
 assert orders==['BND','VTI','VXUS'],orders
 click('[data-pair="VBS-VT"]')
 assert pg.locator('[data-instrument=VT]').count()
def chart_limits():
 v=profile('DE','DE',capital=99999999999,net=99999999999,expense=1,draw=11111111111,until=60,duration=60)
 setup(v)
 for w in [320,480,768,1280]:
  pg.set_viewport_size(dict(width=w,height=810))
  pg.evaluate("()=>window.dispatchEvent(new Event('resize'))")
  outside=pg.locator('#plot svg').evaluate("""s=>{
   const rect=s.getBoundingClientRect()
   return Array.from(s.querySelectorAll('text')).filter(e=>e.getBoundingClientRect().left<rect.left-1||e.getBoundingClientRect().right>rect.right+1).map(e=>e.textContent)
  }""")
  assert not outside,(w,outside)
  for point in (0,60,120):
   pg.locator('#point').fill(str(point))
   assert int(pg.locator('#yearNumber').text_content())==point
   assert pg.locator('#plot svg circle').count()==3
def pending_country():
 setup(housing);edit(1)
 pg.fill('#search-country','zzzzzz')
 pg.evaluate('document.querySelector("form").requestSubmit()')
 assert pg.locator('#search-country').count(),'used old country'
 assert pg.input_value('#search-country')=='zzzzzz'
 assert pg.locator('[aria-invalid=true]').count() and pg.locator('#error').inner_text()
 pg.press('#search-country','Escape')
 submit()
 assert pg.locator('.result').is_visible()
def unconfirmed_home():
 setup({**housing,'houseCountry':None});edit(2)
 pg.fill('#search-destination','FR');pg.press('#search-destination','Enter')
 submit()
 assert pg.locator('[name=price]').count(),'replaced DE property and custom fees with FR defaults without showing the change'
 assert pg.input_value('[name=houseCountry]')=='FR'
 assert pg.input_value('[name=price]')=='100000'
 act('cancelEdit')
 assert 'Германия' in pg.locator('.homePlan h2').inner_text() and '0,049%' in pg.locator('.homePlan').inner_text()
 # An explicitly selected property abroad stays there.
 setup({**housing,'houseCountry':'ES'});edit(2)
 pg.fill('#search-destination','FR');pg.press('#search-destination','Enter');submit()
 assert 'Испания' in pg.locator('.homePlan h2').inner_text() and '0,049%' in pg.locator('.homePlan').inner_text()
def partial_passports():
 pg.fill('#search-citizen0','IR');pg.press('#search-citizen0','Enter')
 assert pg.locator('#stop').is_visible() and pg.locator('button[type=submit]').is_disabled()
 pg.fill('#search-citizen0','DE');pg.press('#search-citizen0','Enter')
 assert pg.locator('#stop').is_hidden()
 pg.fill('#search-country','DE');pg.press('#search-country','Enter')
 act('more');pg.fill('#search-citizen1','US');pg.press('#search-citizen1','Enter')
 assert pg.locator('#stop').is_visible()
 act('more')
 assert pg.locator('#stop').is_visible() and pg.locator('button[type=submit]').is_disabled(),'new blank passport hid known US status'
 act('omit1');act('omit1')
 assert pg.locator('#stop').is_hidden()
def no_matches():
 pg.fill('#search-country','zzzzz')
 msg=pg.locator('.countryList').inner_text()
 assert 'проверьте' not in msg.lower() and 'check ' not in msg.lower(),msg

def simpler_form():
 assert not pg.locator('[name=noETF]').count()
 setup(profile('DE','DE'));edit(3)
 assert not pg.locator('[name=existing],[name=debt],.debtFields').count()
 text=pg.locator('form').inner_text().lower()
 for word in ('капитал','резерв','рыночн','недвижим'):assert word in text
 act('cancelEdit');edit(4)
 click('[name=housing][value="1"]')
 assert 'ипотек' in pg.locator('.choice').nth(1).inner_text().lower()
 fill('homeValue',210000);fill('outstanding',72000)
 assert '138000' in ''.join(pg.inner_text('#homePreview').split())
 submit()
 visible=''.join(pg.inner_text('.homePlan').split())
 assert '138000' in visible and '233000' in visible
 assert '92000' in ''.join(pg.inner_text('.dashboard').split())
 edit(4);click('[name=housing][value="3"]');fill('existing',1001);submit()
 assert pg.inner_text('#error')
 click('[name=housing][value="0"]');submit()
 assert not pg.locator('.homePlan').count()
 edit(11)
 assert 'индексн' in pg.inner_text('form').lower() and 'фонд' in pg.inner_text('form').lower()
def goals():
 setup(profile('DE','DE'));edit(5)
 assert pg.locator('[name=duration]').evaluate_all('xs=>xs.map(x=>+x.value)')==[30,45,60]
 assert 'ипотек' not in pg.inner_text('form').lower()
 click('[name=duration][value="45"]')
 click('[name=goal][value="1"]')
 assert not pg.locator('[name=duration],[name=draw]').count()
 fill('until',5);fill('purchase',0);submit()
 assert pg.inner_text('#error')
 fill('purchase',700000);submit()
 assert pg.locator('#point').get_attribute('max')=='5'
 assert '700000' in ''.join(pg.inner_text('#purchasePlan').split())
 assert 'увелич' in pg.inner_text('#purchasePlan').lower()
 edit(5);fill('purchase',1000);submit()
 assert 'хватает' in pg.inner_text('#purchasePlan').lower()
 edit(5);click('[name=goal][value="0"]')
 assert not pg.locator('[name=purchase]').count()
 assert pg.locator('[name=duration]:checked').input_value()=='45'
 submit()
 assert not pg.locator('#purchasePlan').count()
 assert pg.locator('#point').get_attribute('max')=='50'
def goal_rounding():
 setup(profile('LT','LT',until=5,duration=0,housing=1,homeValue=210000,outstanding=72000))
 def number(cell):
  import re
  return int(re.sub(r'[^0-9]','',cell.inner_text()))
 total=number(pg.locator('#purchasePlan b').nth(1))
 chart=number(pg.locator('#chartFigures b').nth(1))
 parts=sum(map(number,pg.locator('#assetYear .baseParts b').all()))
 assert total==chart==parts==230045,(total,chart,parts)
 assert number(pg.locator('#purchasePlan b').nth(2))==300000-total
 assert number(pg.locator('#purchasePlan b').nth(3))==1102
def manual_restore():
 # R88. Undo the unusable order without discarding earlier broker choices.
 setup(profile('LT','LT'))
 click('[data-only=SWED]')
 click('[data-pair=SWED-SWB]')
 assert pg.locator('.halted').count()
 assert pg.locator('[data-act=undoSelection]').count()==1
 act('undoSelection')
 assert pg.locator('[data-broker]:checked').evaluate_all('xs=>xs.map(x=>x.dataset.broker)')==['SWED']
 assert pg.locator('#routes .order').count()==3
 act('restore')
 assert pg.locator('[data-broker]:checked').count()==4
def alternatives():
 setup(profile('LT','LT'))
 brokers=pg.locator('[data-broker]').evaluate_all('xs=>xs.map(x=>x.dataset.broker)')
 assert brokers==['SWED','IB','LY','T212'],brokers
 assert '4' in pg.inner_text('#alternatives summary')
 for k in brokers:
  click('[data-only="'+k+'"]')
  assert pg.locator('#routes .order').evaluate_all('xs=>[...new Set(xs.map(x=>x.dataset.company))]')==[k]
 act('restore')
 assert len(pg.locator('#routes .account').all())==2

with sync_playwright() as pw:
 b=launch(pw)
 ctx=b.new_context(viewport={'width':360,'height':800},locale='ru-RU')
 install_fixture(ctx)
 for code,fn in [('R47-US',substitute),('R48-DE',tiny),('R49-RU',lambda:precise('RU')),('R49-EN',lambda:precise('EN')),('R50-currency',changed_currency),('R51-reset',reset_edit),('R52-early',early),('R53-mutual',mutual),('R54-cash',no_credit),('R55-axis',chart_limits),('R56-draft',pending_country),('R57-home',unconfirmed_home),('R58-partial',partial_passports),('R59-search',no_matches),('R84-form',simpler_form),('R85-goals',goals),('R86-brokers',alternatives),('R87-rounding',goal_rounding),('R88-restore',manual_restore),('R94-banks',banks)]:
  pg=ctx.new_page()
  errors=[]
  try:
   load_form(pg,host,errors)
   pg.set_default_timeout(5000)
   fn()
   assert not errors,errors
   assert not pg.evaluate('document.documentElement.scrollWidth>innerWidth')
   out[code]=True
  except Exception:
   print(code,errors);traceback.print_exc()
   out[code]=False
  finally:pg.close()
 b.close()
print(out)
if os.environ.get('QA_OUT'):(Path(os.environ['QA_OUT'])/'audit-ui.json').write_text(json.dumps(out,indent=2))
assert all(out.values())

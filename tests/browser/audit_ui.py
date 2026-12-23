"""Reproduce edits and resets on the actual form. Run against a local checkout or a published domain."""
from pathlib import Path
import os,json,shutil,tempfile,traceback,sys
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
def navigation():
 w=pg.viewport_size['width'];lang='ru'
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
def ib_introducer():
 for lang in ('RU','EN'):
  setup(profile('LR','LR','LRD',lang=lang,capital=8000000,expense=150000,net=230000))
  t=pg.locator('#routes').inner_text()
  assert 'IB Liberia' in t and ('3 банковских дней' if lang=='RU' else '3 banking days') in t
  assert pg.locator('#routes a[href*="ibliberia.com/"]').first.is_visible()
  assert pg.locator('#routes a[href*="trade.gov/"]').first.is_visible()
 for lang in ('RU','EN'):
  setup(profile('KH','DE','USD',capital=135000,lang=lang))
  t=pg.locator('#routes').inner_text()
  assert 'Canadia Bank' in t and '100 000 USD' in t and ('деклараци' if lang=='RU' else 'declaration') in t
  assert pg.locator('#routes a[href*="opendevelopmentmekong.net/"]').first.is_visible()
  setup(profile('KI','AU','AUD',lang=lang))
  assert pg.locator('#routes a[href*="anz.com/kiribati/"]').first.is_visible()
  assert 'Stake' not in pg.locator('#routes').inner_text()
 setup(profile('NU','NZ','NZD'))
 assert pg.locator('#routes a[href*="kiwibank.co.nz/"]').count()==2
 assert 'Stake' not in pg.locator('#routes').inner_text()
 for c,ccy in [('CH','CHF'),('AE','AED'),('GG','GBP')]:
  setup(profile(c,'RU',ccy))
  if c!='GG':click('[data-only="IB"]')
  section=pg.locator('#routes')
  text=section.inner_text()
  assert 'Principal Trading Account' in text and 'IBUK' in text and 'Interactive Brokers LLC' in text and 'SEC 8-47257' in text and 'SIPC' in text,c
  links=section.locator('a').evaluate_all("ls=>ls.map(x=>x.href)")
  assert any('formdb=6207' in url for url in links) and all('formdb=3203' not in url for url in links),c
  assert any('formdb=4677' in url for url in links)==(c=='AE'),c
  assert ('DIFC' in text)==(c=='AE')
  assert any('interactivebrokers.co.uk/en/pricing/commissions-stocks' in url for url in links)
def hapi_cash():
 setup(profile('JM','JM','JMD'))
 section=pg.locator('#routes')
 text=section.inner_text()
 assert 'Hapi Securities LLC' in text and 'SEC 8-70646' in text and 'SIPC' in text
 links=section.locator('a').evaluate_all("ls=>ls.map(x=>x.href)")
 assert all('https://hapi.trade/en/stock/'+ticker in links for ticker in ('VT','BND'))
 assert any('hapi-fees-schedule.pdf' in link for link in links)
 assert 'Apex Clearing' in text and 'W-8BEN' in text
 # R120. Funding costs belong to the bank transfer in the residence country.
 for c,lang,expected,article in [
    ('PA','RU',['Airtm','0,65%','2,99','100000'],'10244649'),
    ('DO','RU',['Momento','0,90%','1,99','DOP'],'10244625'),
    ('CO','EN',['PSE','0.45%','1.99','30000'],'10244515'),
    ('EC','RU',['ISD','5%','Pichincha','Guayaquil'],'10244599'),
    ('PE','EN',['Cross Payments','0.45%','2.99'],'10244510'),
    ('MX','RU',['SPEI','0,45%','25000'],'10244556')]:
  setup(profile(c,c,'USD',destination='US',capital=850000,lang=lang))
  content=section.inner_text()
  assert all(q in content for q in expected),(c,expected,content[-580:])
  url=section.locator('a[href*="/'+article+'-"]').first.get_attribute('href')
  assert url.startswith('https://help.hapi.trade/es/')
  if c=='DO':
   import fitz
   with tempfile.TemporaryDirectory() as work:
    with pg.expect_download() as dl:act('print')
    file=Path(work)/'hapi.pdf'
    dl.value.save_as(file)
    with fitz.open(file) as doc:
     assert url in [link.get('uri') for p in doc for link in p.get_links()]
     assert 'Momento' in ''.join(p.get_text() for p in doc)
def stopped_address():
 # R126. An ordinary bank transfer and a securities transfer have different conditions.
 for lang in ('RU','EN'):
  setup(profile('NA','RU','NAD',lang=lang))
  assert 'NAD' in pg.locator('#routes').inner_text() and '2026/01' in pg.locator('#routes').inner_text()
  assert pg.locator('#routes a[href*="bon.com.na"]').first.is_visible()
  z=fill_form(pg,profile('NA','DE','NAD',capital=2003001,lang=lang))
  assert 'NAMRA' in z['stop'] and not z['orders'] and not z['pdf'],z['stop']
 for lang,permit,authority in [('RU','ВНЖ в стране проживания','Центрального банка Самоа'),('EN','permit in the country of residence','Central Bank of Samoa')]:
  for c in ['NO','IS','LI']:
   z=fill_form(pg,profile(c,'RU',lang=lang,permit='none'))
   assert permit in z['stop'] and not z['orders'],(c,lang,z['stop'])
  for c,ccy,bank,domain in [('WS','WST',authority,'www.cbs.gov.ws'),
      ('UA','UAH','6211','zakon.rada.gov.ua'),
      ('SB','SBD','портфельные инвестиции' if lang=='RU' else 'portfolio investment','www.cbsi.com.sb'),
      ('SN','XOF','75%','www.bceao.int'),
      ('CN','CNY','материковом Китае' if lang=='RU' else 'mainland China','www.safe.gov.cn'),
      ('FJ','FJD','Резервного банка Фиджи' if lang=='RU' else 'Reserve Bank of Fiji','www.rbf.gov.fj'),
      ('BZ','BZD','Центрального банка Белиза' if lang=='RU' else 'Central Bank of Belize','www.centralbank.org.bz'),
      ('BB','BBD','Центрального банка Барбадоса' if lang=='RU' else 'Central Bank of Barbados','www.centralbank.org.bb')]:
   for scenario in [profile(c,'AU',ccy,lang=lang),profile('DE','DE',lang=lang,moving=True,moveDate='2028-07',future=c)]:
    z=fill_form(pg,scenario)
    assert bank in z['stop'] and not z['orders'] and not z['pdf'],(lang,c,z['stop'])
    if c=='UA':
     assert ('за рубежом' if lang=='RU' else 'held abroad') in z['stop']
     assert '14' in z['stop']
    if c=='FJ':
     assert ('приостановлены' if lang=='RU' else 'suspended') in z['stop'] and '2026' in z['stop']
    assert pg.locator('a[href^="https://'+domain+'/"]').first.is_visible(),(lang,c)
def hk_custody():
 setup(profile('HK','US','HKD',us=True))
 section=pg.locator('#routes')
 text=section.inner_text()
 assert 'Charles Schwab, Hong Kong, Ltd.' in text and 'Charles Schwab & Co., Inc.' in text
 assert 'SIPC' in text and 'VT' in text and 'BND' in text
 links=section.locator('a').evaluate_all("ls=>ls.map(x=>x.href)")
 for path in ['account-protection','pricing','investment-products/etf-trading','us-expat-investing','fund-your-account']:
  assert 'https://www.schwab.com.hk/'+path in links,(path,links)
 assert not any('international.schwab.com/' in url for url in links)
def banks():
 # R115. A new customer must be able to fund a liquid local account.
 for c,unit,low in [('KH','KHR',1333),('UZ','UZS',333),('KW','KWD',166),('OM','OMR',33)]:
  for ccy,expense in [('EUR',1500),(unit,low)]:
   setup(profile(c,c,ccy,expense=expense,net=2600))
   box=pg.locator('#totalDetails')
   assert 'Текущий счёт' in box.text_content() and not box.locator('a').count(),(c,ccy)
 for unit,expenses in [('KHR',1334),('USD',1000)]:
  setup(profile('KH','KH',unit,expense=expenses))
  assert 'Canadia Bank' in pg.locator('#totalDetails').text_content()
 for c,expected in [('CH',['UBS','Источник']),('PL',['PKO Bank Polski','Источник']),('LT',['Swedbank','Источник','Luminor','Источник']),('DE',['Comdirect','Источник','ING','Источник']),('RS',['Raiffeisen banka','Источник']),('KH',['Canadia Bank · Savings Account','Источник']),
                   ('MD',['maib','Источник']),('KG',['BakAi Bank','Источник']),
                   ('UZ',['Ipak Yuli · Foydali-14','Источник']),('KW',['NBK · Savings Account','Источник']),('OM',['Bank Muscat · Al Mazyona','Источник'])]:
  currency={'KH':'USD','UZ':'UZS','KW':'KWD','OM':'OMR'}.get(c,'EUR')
  setup(profile(c,c,currency))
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
 # R146. Для крупной покупки нет даты начала регулярных выплат.
 assert 'к началу снятий' not in pg.inner_text('#routes').lower()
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
 assert total==chart==parts==225334,(total,chart,parts)
 assert number(pg.locator('#purchasePlan b').nth(2))==300000-total
 assert number(pg.locator('#purchasePlan b').nth(3))==1197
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
 # R147. A hidden copy of withdrawn terms is not live evidence.
 sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'sources'))
 from web_fetch import visible_terms
 probe=b.new_page()
 probe.set_content('<nav>Old offer</nav><main>New terms<span style="display:none">Old offer</span><script type="text/plain">Old offer</script></main>')
 assert visible_terms(probe)=='New terms'
 probe.close()
 ctx=b.new_context(viewport={'width':360,'height':800},locale='ru-RU')
 install_fixture(ctx)
 for code,fn in [('Header',navigation),('R47-US',substitute),('R48-DE',tiny),('R49-RU',lambda:precise('RU')),('R49-EN',lambda:precise('EN')),('R50-currency',changed_currency),('R51-reset',reset_edit),('R52-early',early),('R53-mutual',mutual),('R54-cash',no_credit),('R55-axis',chart_limits),('R56-draft',pending_country),('R57-home',unconfirmed_home),('R58-partial',partial_passports),('R59-search',no_matches),('R84-form',simpler_form),('R85-goals',goals),('R86-brokers',alternatives),('R87-rounding',goal_rounding),('R88-restore',manual_restore),('R94-banks',banks),('R97-HK',hk_custody),('R107-IBUK',ib_introducer),('R103-HAPI',hapi_cash),('R108-R109-address',stopped_address)]:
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

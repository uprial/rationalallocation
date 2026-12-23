"""Critical interactions with the actual page. Uses the tested snapshot without opening a listening port."""
import re, shutil, pathlib, os, json
from playwright.sync_api import sync_playwright
from fixture import install_fixture, launch, language
rates=json.loads((pathlib.Path(__file__).resolve().parents[2]/'data/housing/rates.json').read_text())['ECB']['markets']
site='http://127.0.0.1:3198/'
if not os.environ.get('SITE'):os.environ['RA_FIXTURE']='1'
def run(b,touch):
 p=b.new_page(viewport=dict(width=360 if touch else 1280,height=820),has_touch=touch,is_mobile=touch)
 install_fixture(p.context)
 p.set_default_timeout(5300)
 errs=[]
 p.on('pageerror',lambda e:errs.append(e.stack))
 p.goto(os.environ.get('SITE',site))
 def val(n):return p.input_value('[name='+n+']')
 def field(n,v):p.fill('[name='+n+']',str(v))
 def choose(i):p.locator('.choice').nth(i).click()
 def act(k):p.locator('[data-act='+k+']:visible').first.click()
 def digits(sel):return re.sub(r'\D','',p.inner_text(sel))
 def sub(bad=False):
  p.click('button[type=submit]')
  assert not errs,errs
  assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  fail=p.locator('#error').count() and bool(p.inner_text('#error'))
  assert bool(fail)==bad,p.inner_text('body')[:400]
 def pick(k,q,c,mouse=False):
  f=p.locator('#search-'+k)
  f.click()
  p.keyboard.type(q)
  if mouse:
   row=p.locator('.countryList [role=option]').filter(has=p.locator('small',has_text=re.compile('^'+c+'$')))
   row.tap() if touch else row.click()
  else:f.press('Enter')
  assert val(k)==c,(q,val(k))
 assert p.locator('.progress span').count()==4
 assert not p.locator('.art,.photocredit').count()
 assert p.locator('.questionHead h1').is_visible()
 assert p.locator('.question').evaluate('q=>Math.abs(q.getBoundingClientRect().left+q.offsetWidth/2-document.documentElement.clientWidth/2)<2')
 assert p.locator('.question').evaluate('q=>q.offsetWidth<=650')
 assert p.locator('.progress .current').count()==1
 assert p.locator('#nav .brochure-link').is_visible()
 assert p.locator('footer a.brochure-link').count()==0

 language(p,'EN')
 pick('country','UK','GB');pick('country','Ukraine','UA')
 p.fill('#search-country',' UK ');p.press('#search-country','Tab');assert val('country')=='GB'
 language(p,'RU')
 pick('country','deutsch','DE',True)
 pick('living','фра','FR',True)
 p.fill('#search-living','');p.press('#search-living','Tab');assert not val('living')
 pick('citizen0','литв','LT')
 p.fill('#search-country','zzzzzz');sub(True);p.press('#search-country','Escape')
 assert val('country')=='DE'
 # R12: an invalid replacement must survive a redraw of a neighbouring field.
 p.fill('#search-country','zzzzzz')
 act('more');pick('citizen1','рф','RU',True)
 assert p.input_value('#search-country')=='zzzzzz',p.input_value('#search-country')
 sub(True);p.press('#search-country','Escape')
 assert val('country')=='DE'
 act('more');f=p.locator('#search-citizen2');f.fill('литва')
 assert not p.locator('.countryList [role=option] small',has_text='LT').count()
 f.press('Escape');act('omit2')
 sub();assert val('currency')=='EUR'
 p.check('[name=moving]');pick('future','KZ','KZ')
 assert p.is_enabled('button[type=submit]') and p.is_hidden('#stop')
 pick('future','BY','BY')
 assert p.is_disabled('button[type=submit]') and p.is_visible('#stop')
 # R95. A move to Canada must clear the prior unsupported-country stop.
 pick('future','Canad','CA')
 assert p.is_enabled('button[type=submit]') and p.is_hidden('#stop')
 assert val('destination')=='CA' and val('currency')=='CAD'
 p.uncheck('[name=moving]');pick('destination','испан','ES')
 assert val('destination')=='ES'
 act('auto');sub();choose(0);sub()
 field('capital',230000);field('expense',2000);field('net',1700)
 assert digits('#savingPreview b').startswith('300') and 'Не хватает' in p.inner_text('#savingPreview')
 field('net',4300);assert digits('#savingPreview b')=='2300'
 assert p.locator('.progress span').count()==4
 sub();choose(3)
 assert not p.locator('[name=net],[name=expense],[name=monthly],[name=debt]').count()
 assert p.locator('[name=existing]').count()==1
 assert float(val('rate'))==rates['DE'][1]
 pick('houseCountry','NZ','NZ',True);assert val('cost')=='1' and val('rate')=='5'  # EUR, not NZD
 pick('houseCountry','LT','LT');assert float(val('rate'))==rates['LT'][1] and val('down')=='15'
 field('rate','3.7');choose(2);choose(3);assert val('rate')=='3.7'
 pick('houseCountry','герм','DE');assert val('cost')=='6.5' and float(val('rate'))==rates['DE'][1]
 field('rate','5')
 field('price',320000)
 assert '1010' in digits('#homePreview') and '1290' in digits('#homePreview')
 sub()
 p.check('[name=goal][value="0"]');field('until',20)
 p.check('[name=duration][value="30"]');field('draw',2000);sub()

 from rendered import base,clean,check,profile,expected
 for fields in [('holding','experience'),('bond','reaction'),('flight','tip','smooth'),('range',),('knowledge','appetite','owned'),('stock25','band')]:
  for key in fields:
   el=p.locator('[name='+key+']')
   if el.first.get_attribute('type')=='radio':el.nth(base[key]).check()
   else:el.select_option(str(base[key]))
  sub()
 body=p.inner_text('.result');clean(body)
 assert '215960' in digits('.homePlan') and '320000' in digits('.homePlan')
 assert '1290' in digits('.cashflow') and '166770' in digits('.dashboard')
 assert p.locator('.dashboard .assetStack').is_visible()
 assert p.locator('.dashboard .amount').is_visible()
 assert p.locator('#nav .brochure-link').is_visible()
 p.locator('#totalDetails > summary').click()
 assert p.locator('#totalDetails .ledger').first.is_visible()
 p.locator('#totalDetails > summary').click()
 assert 'VWCE' in body and 'EUNA' in body and p.locator('.account').count()==2
 assert p.locator('#scores tbody tr').count()==3
 for selector in ('#costs','#rebalance'):
  p.locator(selector+'>summary').click()
  assert p.locator(selector+' tbody tr').count()>=2
  assert p.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
 # A chart update or a viewport resize must not close the investor's open tables.
 for trigger in ('year','resize'):
  if trigger=='year':
   p.locator('#point').press('Home')
  else:
   p.evaluate("window.dispatchEvent(new Event('resize'))")
  assert p.locator('#costs tbody tr').first.is_visible(),trigger
  assert p.locator('#rebalance tbody tr').first.is_visible(),trigger
 assert p.locator('#costs tbody tr').count()==6
 assert p.locator('#costs tbody th').nth(1).inner_text() in ('Хранение активов','Custody')
 for selector in ('#concentration','#action0'):
  p.locator(selector+'>summary').click()
  assert p.locator(selector).inner_text().strip() and p.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
 assert int(digits('#costs tbody tr:last-child td:last-child'))>int(digits('#costs tbody tr:last-child td:first-of-type'))>0
 # R13: rerouting must restore keyboard focus without a script error.
 p.locator('#alternatives>summary').click()
 broker=p.locator('[data-broker=IB]')
 broker.uncheck()
 assert not errs,errs
 assert broker.evaluate('x=>document.activeElement===x') and 'Interactive Brokers' not in p.locator('.account h3').all_text_contents()
 broker.check()
 assert not errs and broker.evaluate('x=>document.activeElement===x')
 assert p.locator('#routes .reserve').count()
 act('edit');act('goto2')
 p.select_option('[name=currency]','USD');sub()
 assert not val('capital') and not val('net') and not val('expense') and not p.locator('[name=existing]').count()
 act('cancelEdit');assert '166770' in digits('.dashboard')
 act('edit');act('goto3');field('net',4500);sub()
 assert '1290' not in digits('.cashflow') and '166770' in digits('.dashboard') and '1490' in digits('.cashflow')

 v=profile('DE','DE',moving=True,future='CA',moveDate=str(p.evaluate('new Date().getFullYear()+1'))+'-12',capital=230000)
 check(p,v,expected([v])[0])
 assert p.locator('#future .order').count() and 'TD' in p.locator('#future').inner_text()
 v=profile('DE','DE',moving=True,future='US',moveDate=str(p.evaluate('new Date().getFullYear()+1'))+'-12',capital=230000)
 check(p,v,expected([v])[0])
 assert p.locator('#future .order').count() and p.locator('#plot svg').count()
 p.locator('#alternatives>summary').click()
 for item in ['IB','T212']:p.locator('[data-broker='+item+']').click()
 assert 'ING' in p.locator('#routes').inner_text() and p.locator('#routes .order').count()
 p.locator('[data-broker=ING]').click()
 assert p.is_visible('.halted') and not p.locator('.order,[data-act=print]').count()
 act('restore')
 assert p.is_visible('#routes')
 act('reset');act('confirmReset')
 pick('country','KZ','KZ')
 pick('citizen0','RU','RU')
 assert p.is_enabled('button[type=submit]') and p.is_hidden('#stop')
 pick('citizen0','BY','BY')
 assert p.is_disabled('button[type=submit]') and p.is_visible('#stop')
 pick('country','LT','LT');pick('citizen0','BY','BY')
 p.select_option('[name=permit]','none')
 assert p.is_disabled('button[type=submit]')
 p.select_option('[name=permit]','temporary')
 assert p.is_enabled('button[type=submit]')
 assert not errs
 p.close()
 return 'touch' if touch else 'keyboard'
with sync_playwright() as pw:
 b=launch(pw)
 result=[run(b,x) for x in (False,True)]
 b.close()
 print('UI regression',result)
 if os.environ.get('QA_OUT'): (pathlib.Path(os.environ['QA_OUT'])/'journey.json').write_text(json.dumps(result))

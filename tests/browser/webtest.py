from fixture import install_fixture, target, launch, load_form
from playwright.sync_api import sync_playwright
from rendered import check,profile,expected,high,clean,observation
from pathlib import Path
import fitz,sys,shutil,json,re,os
from datetime import date
host=target(sys.argv[1] if len(sys.argv)>1 else None)
out=Path('screens');out.mkdir(exist_ok=True)
move=str(date.today().year+1)+'-08'
cases=[
 profile(),profile(exclude_funds=True),profile('US','US','USD',exclude_funds=True),profile('US','US','USD',capital=980000),
 profile('LT','LT',until=0,duration=60,currency='USD',capital=432000,net=0),
 profile('DE','DE',capital=3000),profile('DE','RU+DE',housing=3,price=320000,capital=230000,houseCountry='DE',down=20,net=4300,expense=2000,cost=6.5,rate=5,term=25),
 profile('CY','RU',until=1,duration=0),profile('PL','BY','PLN',**high),
 profile('AE','BY','AED'),profile('AU','UA','AUD'),profile('LT','RU',moving=True,future='DE',moveDate=move),
 profile('US','BY','USD',until=2,duration=0,purchase=10000),
 profile('LT','RU',housing=2,price=20000,houseCountry='LT',cost=1),
 profile('LT','BY',permit='none'),profile('KZ','BY','KZT'),profile('BE','BY',permit='none'),profile('RU','RU','RUB'),
 profile('LT','LT',restricted=True),profile('CY','RU',permit='none'),profile('US','US','USD',until=5,living='FR'),
 profile('DE','DE',moving=True,future='KZ',moveDate=move),profile('LT','RU',future='CY',moving=True,moveDate=move,futurePermit='none'),
 profile(capital=3000,net=1000),profile(housing=2,price=190000,houseCountry='LT',cost=1),profile(capital=3001,net=1000),
 profile('DE','RU',us=True),profile('LT','BY',living='PL'),profile('LT','BY',until=4,us=True),profile('LT','LT',duration=0,until=0),
 profile('NZ','BY','NZD'),profile('NZ','RU','NZD',until=4),profile('MX','RU','MXN'),
 profile('NZ','NZ','NZD',moving=True,future='AU',moveDate=move),
 profile('BE','BY'),profile('BE','RU',housing=1,homeValue=215000,outstanding=52000),profile('BE','BY','GBP',duration=45),profile('BE','BY','USD'),
 profile('PL','PL','PLN',capital=900000),profile('SE','SE','SEK',capital=183000),
 profile('GB','GB','GBP'),profile('IN','IN','INR',capital=3000000),
 profile('CZ','CZ','CZK',until=2,duration=0),profile('NZ','NZ','NZD',until=1,duration=0),
 profile('DE','DE',housing=1,homeValue=215000,outstanding=52000,oldRate=4,oldTerm=14),
 profile('DE','DE',net=1050,expense=1000)]
summary=[];fail=[]
with sync_playwright() as pw:
 b=launch(pw)
 plans=expected(cases)
 for lang in ['RU','EN']:
  pg=b.new_page();install_fixture(pg.context)
  js=[]
  pg.set_default_timeout(12000);load_form(pg,host,js)
  for i,(v,e) in enumerate(zip(cases,plans)):
   v={**v,'lang':lang};w=[320,360,390,430,768,1024,1280,1440][(i+(4 if lang=='EN' else 0))%8]
   pg.set_viewport_size(dict(width=w,height=880))
   code=lang+str(i)
   try:
    z=check(pg,v,e)
    assert not js,js
    if i in (0,1,2,3,6,9,11,14,15,20,23):pg.screenshot(path=out/(code+'.png'),full_page=True)
    # R140. With IBKR LLC in Kazakhstan the DE → KZ move now has orders
    # in both jurisdictions. Check the future account and export in each language.
    if i==21:
     assert {(o[0],o[1],o[6]) for o in e['future']}=={('IB',k,'SEC 8-47257') for k in ('EWG','BND','VT')}
     assert 'SEC 8-47257' in pg.locator('#future').inner_text()
     assert any(o[6]=='C423427' for o in e['orders'])
    if i<14 or i==21 or i>=30:
     assert not z['stop'],z['stop']
     for action in ('edit','print'):
      assert pg.locator(f'.result [data-act={action}]').count()==2
      assert pg.locator(f'.result .bottom [data-act={action}]').is_visible()
     with pg.expect_download() as dl:pg.locator('[data-act=print]:visible').nth(-1 if i%2 else 0).click()
     filename=out/(code+'.pdf');dl.value.save_as(filename)
     with fitz.open(filename) as doc:
      assert 1<=len(doc)<=6
      text='\n'.join(page.get_text() for page in doc);clean(text)
      assert 'Vanguard' in text and 'Schwab' in text
      for page in doc:
       assert page.get_text().strip()
       for x,y,x1,y1,*_ in page.get_text('words'):assert x>=0 and y>=0 and x1<=page.rect.width+.5 and y1<=page.rect.height+.5
      tidy=''.join(text.split()).replace(',','.')
      pdf_links={l.get('uri') for page in doc for l in page.get_links()}
      for val in pg.locator('.cashflow,.homePlan .metrics b,.account .order strong,.account .order b,.account h3').all_inner_texts():
       assert ''.join(val.split()).replace(',','.') in tidy,(code,val)
      for url in pg.locator('.order a,.account .firm a').evaluate_all('(links)=>links.map(a=>a.getAttribute("href"))'):
       assert url in pdf_links,(code,url)
      assert ('Хранение активов' if lang=='RU' else 'Custody') in text
      assert ('Жильё и местные акции' if lang=='RU' else 'Home and local stocks') in ' '.join(text.split())
      if i>=38:
       marker=['XTB','XACTOBLIG','InvestEngine','FLIN','Fio banka','Kiwibank','215','ING'][i-38]
       assert marker in z['text'] and marker in text,(i,marker)
       if e['orders']:assert ('Календарь покупок' if lang=='RU' else 'Purchase calendar') in ' '.join(text.split())
       for url in e['deposits']:assert url in pdf_links and url in z['links']
      if v['housing']==1:
       for n in (215000,52000,163000,258000):assert str(n) in tidy.replace('.','')
      if v['duration']==0:
       assert ('Стоимость покупки' if lang=='RU' else 'Purchase price') in text
       assert ('Снятие в месяц' if lang=='RU' else 'Monthly withdrawals') not in text
       for phrase in ('к началу снятий','before withdrawals','at the start of withdrawals'):
        for result in (text,pg.inner_text('#routes')):
         assert phrase not in ' '.join(result.lower().split()),(code,phrase)
       assert str(v['purchase']) in tidy.replace('.','')
       assert pg.locator('#chartFigures b').nth(1).inner_text()==pg.locator('#purchasePlan b').nth(1).inner_text()
       for val in pg.locator('#purchasePlan b').all_inner_texts():
        assert ''.join(val.split()).replace(',','.') in tidy,val
      assert ('Ежегодная ребалансировка' if lang=='RU' else 'Annual rebalancing') in text
      assert ('Расходы в базовом сценарии' if lang=='RU' else 'Base case costs') in text
      for key,id,ticker,wgt,initial,add,reg,url in e['orders']+e['future']:
       assert ticker in text and reg in text,(ticker,reg)
       assert str(wgt)+'%' in tidy
       for n in [initial,add]:
        if n:assert str(n) in tidy.replace('.',''),(id,n)
      if any(o[0]=='STK' for o in e['orders']):
       assert pg.locator('#routes a[href*="hellostake.com"][href$="/pricing"]').count()==1
       assert 'DriveWealth' in text and 'Stock Lending Settings' in ' '.join(text.split())
       region=v['country'].lower()
       links=pg.locator('#routes a').evaluate_all('(xs)=>xs.map(x=>x.href).filter(x=>x.includes("hellostake.com"))')
       # Pricing, account opening, lending, terms, then one card per distinct holding.
       assert len(set(links))>=4+len([o for o in e['orders'] if o[0]=='STK']) and all('hellostake.com/'+region+'/' in x for x in links),links
      if any(o[0]=='LY' for o in e['orders']):
       links=pg.locator('#routes a[href*="lightyear.com"][href*="/pricing"]').evaluate_all('(xs)=>xs.map(x=>x.href)')
       code='lt-lt' if v['country']=='LT' else 'en-be'
       assert links and all('/'+code+'/' in link for link in links),links
       assert 'Lightyear Europe AS' in text and 'Tagatisfond' in text
       if v['currency']=='EUR':
        assert 'XGAT' in text and 'Tradegate' in pg.locator('#routes').inner_text()
      z['pages']=len(doc)
    else:
     assert z['stop'] and pg.is_disabled('button[type=submit]') and pg.is_visible('#stop'),e
    summary.append(dict(lang=lang,index=i,w=w,pages=z.get('pages',0),stop=e['stop'],observed=observation(z)))
   except Exception as exc:
    print(code,repr(exc)[:320],flush=True);fail.append(code)
    pg.reload()
   if len(fail)>5:break
  pg.close()
 b.close()
Path('web.json').write_text(json.dumps(summary,ensure_ascii=False))
print('Checked',len(summary),'PDFs',sum(bool(x['pages']) for x in summary),'failures',fail)
assert not fail and len(summary)==92 and sum(bool(x['pages']) for x in summary)==62

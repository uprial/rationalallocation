from fixture import install_fixture
from playwright.sync_api import sync_playwright
from pathlib import Path
import time,os,json,sys,statistics,re,shutil
from urllib.parse import urlparse
from datetime import date
host=os.environ.get('SITE','http://127.0.0.1:3198/')
if not os.environ.get('SITE'):os.environ['RA_FIXTURE']='1'
else:os.environ.pop('RA_FIXTURE',None)
name=sys.argv[1]
def launch(pw,t):
 params={}
 if t in ['chrome','edge','chromium']:params['executable_path']=os.environ.get(t.upper()) or shutil.which({'chrome':'google-chrome','edge':'microsoft-edge','chromium':'chromium'}[t])
 return getattr(pw,'chromium' if t in ['chrome','edge'] else t).launch(**params)
def run(w,h,locale,touch,extra):
 ctx=b.new_context(viewport=dict(width=w,height=h),has_touch=touch,is_mobile=touch and name!='firefox',locale=locale)
 install_fixture(ctx)
 pg=ctx.new_page()
 pg.set_default_timeout(6200)
 error=[];requests=[]
 pg.on('pageerror',lambda e:error.append(str(e)))
 pg.on('request',lambda r:requests.append([r.method,r.url]))
 pg.goto(host,wait_until='load')
 pg.evaluate('document.fonts.ready')

 from rendered import check,profile,expected,exclude,clean
 lang=locale[:2].upper();times=[]
 pg.select_option('#lang',lang);assert pg.locator('#lang').input_value()==lang
 before=pg.evaluate('()=>[localStorage.length,sessionStorage.length,document.cookie]')
 count=len(requests)
 vs=[profile(lang=lang),profile('US','US','USD',lang=lang,noETF=True),profile('KZ','RU','KZT',lang=lang),profile('LT','RU','EUR',noETF=True,lang=lang)]
 if extra:vs.extend([profile('DE','DE',lang=lang,housing=3,houseCountry='DE',price=85000,down=20,rate=4,cost=2,term=20),profile('US','US','USD',lang=lang,capital=800000)])
 for v,e in zip(vs,expected(vs)):
  start=time.monotonic();z=check(pg,v,e);times.append(round((time.monotonic()-start)*1000))
  if not e['stop']:
   assert pg.locator('#plot svg').count()
   pg.locator('#scores summary').click();assert pg.locator('#scores table').is_visible()
   assert pg.evaluate('document.documentElement.scrollWidth<=innerWidth')
   if extra:exclude(pg,z)
 assert not error,error
 after=pg.evaluate('()=>[localStorage.length,sessionStorage.length,document.cookie]')
 assert before==after and before[:2]==[0,0]
 for method,url in requests[count:]:
  assert method=='GET' and urlparse(url).hostname==urlparse(host).hostname and not urlparse(url).query,(method,url)
 assert not any('pdf-lib' in r[1] for r in requests)
 if extra:
  pg.reload();assert not pg.locator('.result').count() and not pg.input_value('[name=country]')
  pg.locator('[data-act=method]:visible').first.click();clean(pg.locator('dialog').inner_text())
  pg.locator('[data-act=close]').first.click()
 out=dict(engine=name,version=b.version,size=[w,h],lang=locale,touch=touch,tests=len(vs),times=times,requests=len(requests),storage=after)
 print(w,h,locale,times,'ok',flush=True)
 ctx.close()
 return out
def speed():
 pg=b.new_page(viewport=dict(width=360,height=800))
 s=pg.context.new_cdp_session(pg);s.send('Network.enable');s.send('Network.setCacheDisabled',{'cacheDisabled':True})
 s.send('Network.emulateNetworkConditions',dict(offline=False,latency=150,downloadThroughput=1500000/8,uploadThroughput=750000/8))
 s.send('Emulation.setCPUThrottlingRate',{'rate':4})
 pg.goto(host,wait_until='load',timeout=40000)
 pg.evaluate("document.fonts.ready")
 pg.locator('#search-country').first.click()
 metrics=pg.evaluate('''() => ({ready:performance.getEntriesByType('navigation')[0].domContentLoadedEventEnd,paint:performance.getEntriesByType('paint').map(a=>[a.name,a.startTime]),load:performance.getEntriesByType('navigation')[0].loadEventEnd,total:performance.getEntriesByType("resource").reduce((a,r)=>a+r.transferSize,0),resources:performance.getEntriesByType('resource').map(a=>a.name.split('/').pop())})''')
 assert 'pdf-lib.js' not in metrics['resources']
 Path('slow.json').write_text(json.dumps(metrics))
 pg.close()
with sync_playwright() as pw:
 b=launch(pw,name)
 if name=='chrome' and os.environ.get('RA_FIXTURE')!='1':speed()
 sizes={'chrome':[(360,800,'ru-RU',True,False),(1280,900,'ru-RU',False,True)],'webkit':[(390,844,'ru-RU',True,False),(844,390,'en-GB',True,False),(768,1024,'en-GB',True,False)],'edge':[(1366,768,'en-GB',False,False)],'firefox':[(1024,768,'ru-RU',False,False)],'chromium':[(1280,860,'ru-RU',False,True)]}
 out=[run(*params) for params in sizes[name]]
 Path(name+'.json').write_text(json.dumps(out,ensure_ascii=False))
 b.close()

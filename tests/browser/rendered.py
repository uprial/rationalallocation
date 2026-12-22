"""Shared black-box assertions for the visible HTML, downloadable PDF and stop screens."""
import json,re,subprocess
from pathlib import Path
src=Path(__file__).resolve().parent
path=(src/'path.js').read_text()
base=dict(net=3000,expense=1000,capital=95000,until=20,duration=25,draw=1000,income=0,holding=4,experience=2,bond=2,range=1,flight=1,tip=1,reaction=2,smooth=1,knowledge=2,appetite=1,owned=2,stock25=2,band=2,housing=0,permit='temporary',futurePermit='temporary',lang='RU')
high=dict(reaction=3,bond=3,experience=4,flight=0,tip=0,range=2,smooth=0,knowledge=3,appetite=2,owned=3,stock25=3,band=4)
def profile(c='LT',p='BY',currency='EUR',**kwargs):
 return {**base,'country':c,'citizens':p.split('+'),'destination':c,'currency':currency,**kwargs}
def expected(v):
 return json.loads(subprocess.check_output(['node',str(src.parent/'change'/'expected.cjs')],input=json.dumps(v).encode()))
bad=(src.parent/'fixtures'/'no-delegation.txt').read_text().strip()
def clean(s):
 m=re.search(bad,s,re.I)
 assert not m,s[max(0,m.start()-38):m.end()+52]
def check(pg,v,e):
 z=pg.evaluate(path,v)
 clean(z['text'])
 assert not z['invalid'] and not z['overflow'],(z['title'],z['invalid'],z['overflow'])
 assert bool(z['stop'])==bool(e['stop']),(z['stop'],e['stop'],z['title'])
 if e['stop']:
  assert not z['orders'] and not z['future'] and not z['pdf'] and not z['mix']
  return z
 assert z['orders'] and z['pdf'] and z['mix']==e['mix'],(z['mix'],e['mix'])
 assert [r[:2] for r in z['orders']]==[r[:2] for r in e['orders']],(z['orders'],e['orders'])
 assert z['future']==[r[:2] for r in e['future']]
 for a,r in zip(z['orders'],e['orders']):
  compact=''.join(a[2].split()).replace(',','.')
  assert r[2] in a[2] and str(r[3])+'%' in compact and r[6] in z['text'],(a,r)
  for n in r[4:6]:
   if n:assert str(n) in compact.replace('.',''),(n,compact)
 assert not pg.locator('#routes .order').evaluate_all('(xs)=>xs.some(x=>!x.getClientRects().length)')
 assert pg.locator('#routes .order').evaluate_all('(xs)=>xs.map(x=>x.querySelector("a").href)')==[r[7] for r in e['orders']]
 return z
def exclude(pg,z):
 key='-'.join(z['orders'][0][:2])
 pg.locator('[data-pair="'+key+'"]').first.evaluate('(x)=>x.click()')
 assert key not in pg.locator('#routes .order').evaluate_all('(xs)=>xs.map(x=>x.dataset.company+"-"+x.dataset.instrument)')
 clean(pg.locator('main').text_content())
 if pg.locator('.halted').count():pg.locator('[data-act=restore]').evaluate('(x)=>x.click()')
 else:pg.locator('[data-pair="'+key+'"]').first.evaluate('(x)=>x.click()')
 assert [r[:2] for r in z['orders']]==pg.locator('#routes .order').evaluate_all('(xs)=>xs.map(x=>[x.dataset.company,x.dataset.instrument])')

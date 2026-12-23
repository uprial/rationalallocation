"""Shared black-box assertions for the visible HTML, downloadable PDF and stop screens."""
import json,re,subprocess
from hashlib import sha256
from pathlib import Path
src=Path(__file__).resolve().parent
path=(src/'path.js').read_text()
samples=json.loads((src.parent/'fixtures'/'profiles.json').read_text())
base=dict(samples['base'],lang='RU',duration=30)
high=samples['high']
def profile(c='LT',p='BY',currency='EUR',**kwargs):
 v={**base,'country':c,'citizens':p.split('+'),'destination':c,'currency':currency,**kwargs}
 if v['housing']==1:v.setdefault('homeValue',180000)
 if not v['duration']:v.setdefault('purchase',300000)
 return v
def expected(v):
 return json.loads(subprocess.check_output(['node',str(src.parent/'change'/'expected.cjs')],input=json.dumps(v).encode()))
bad=(src.parent/'fixtures'/'no-delegation.txt').read_text().strip()
def clean(s):
 m=re.search(bad,s,re.I)
 assert not m,s[max(0,m.start()-38):m.end()+52]
def observation(view):
 # Keep what the visitor actually saw separate from the Node reference calculation.
 fields=('stop','orders','future','mix','pdf','links')
 return {**{k:view[k] for k in fields}, 'text_sha256':sha256(view['text'].encode()).hexdigest()}
def fill_form(pg,v):
 return pg.evaluate(path,v)
def check(pg,v,e):
 z=fill_form(pg,v)
 clean(z['text'])
 assert not z['invalid'] and not z['overflow'],(z['title'],z['invalid'],z['overflow'])
 assert bool(z['stop'])==bool(e['stop']),(z['stop'],e['stop'],z['title'])
 if e['stop']:
  assert not z['orders'] and not z['future'] and not z['pdf'] and not z['mix']
  return z
 assert (z['orders'] or e['deposits'] and all(url in z['links'] for url in e['deposits'])) and z['pdf'] and z['mix']==e['mix'],(z['mix'],e['mix'])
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
 if pg.locator('.halted').count():pg.locator('[data-act=undoSelection]').evaluate('(x)=>x.click()')
 else:pg.locator('[data-pair="'+key+'"]').first.evaluate('(x)=>x.click()')
 assert [r[:2] for r in z['orders']]==pg.locator('#routes .order').evaluate_all('(xs)=>xs.map(x=>[x.dataset.company,x.dataset.instrument])')

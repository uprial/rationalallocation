"""Replay each reference profile in the application and compare all nine visible weights."""
from pathlib import Path
import json,shutil,os,sys
from playwright.sync_api import sync_playwright
from rendered import src,profile,check,expected
from fixture import install_fixture
raw=json.loads((src.parent/'fixtures'/'originals.json').read_text())['profiles']
# Independently transcribed Schwab horizon exceptions and model portfolios, pages 2–4.
def fixture(p):
 a=list(map(int,p['vg']));b=list(map(int,p['sc']))
 until,duration=p['answers'][:2]
 return profile('DE','DE',until=until,duration=duration,income=5-a[4],holding=a[1]-1,experience=a[2]-1,bond=a[5]-1,range=a[6]-1,flight=a[7]-1,tip=a[8]-1,reaction=a[9]-1,smooth=a[10]-1,knowledge=b[2]-1,appetite=b[3]-1,owned=b[4]-1,stock25=b[5]-1,band=b[6]-1)
def answer(p):
 vg=p['vanguard']
 sc={0:[0,40,60],20:[20,50,30],40:[40,50,10],60:[60,35,5],80:[80,15,5],95:[95,0,5]}[p['schwabStocks']]
 return [vg,sc,[(x+y)/2 for x,y in zip(vg,sc)]]
site=os.environ.get('SITE','http://127.0.0.1:3198/')
if 'SITE' not in os.environ:os.environ['RA_FIXTURE']='1'
vs=list(map(fixture,raw))
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'))
 pg=b.new_page();install_fixture(pg.context)
 pg.goto(site)
 rows=[]
 for p,v,e in zip(raw,vs,expected(vs)):
  z=check(pg,v,e)
  assert z['orders'] and z['mix']==answer(p)[-1],p
  table=pg.locator('#scores tbody tr').evaluate_all("""rows=>rows.map(tr=>[...tr.querySelectorAll('td')].map(t=>parseFloat(t.textContent.replace(',','.'))))""")
  assert table==answer(p),(p['title'],table,answer(p))
  rows.append(dict(title=p['title'],weights=table))
 assert len(rows)==12
 b.close()
 if os.environ.get('QA_OUT'):(Path(os.environ['QA_OUT'])/'reference-ui.json').write_text(json.dumps(rows,ensure_ascii=False))
 print('Original profiles, three rows × three weights',len(rows))

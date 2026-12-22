"""Black box. Enter synthetic answers through the form, audit the rendered orders, never read plan state."""
import json,os,sys,shutil,re,csv,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
from fixture import install_fixture
root=Path(__file__).parent
live='--live' in sys.argv
region_mode='--regions' in sys.argv
if live:
 os.environ.pop('RA_FIXTURE',None)
else:
 os.environ['RA_FIXTURE']='1'
site=os.environ.get('SITE','https://rationalallocation.com/') if live else 'http://127.0.0.1:3198/'
states='AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE AU CA NZ GB US'.split()
matrix=json.loads((root.parent/'fixtures'/'ru-by.json').read_text())
units={**matrix['EU'],**matrix['FVEY']}
assert len(set(states))==32 and set(states)==set(units)
assert len(matrix['EU'])==27 and set(matrix['FVEY'])=={'AU','CA','NZ','GB','US'}
passports=('RU','BY','RU+BY','BY+RU')
def main_mode(c):return 'permit-temporary' if c in matrix['EU'] else 'basic'
def reference(c,ids,mode):
 return mode.startswith('permit-') or mode=='basic' and '+'.join(ids) in passports
region_spec=json.loads((root.parent/'fixtures'/'regions.json').read_text())
region_units={**region_spec['europe'],**region_spec['additional']}
cases=[]
for c in states:
 for p in (['RU','BY'] if live else ['RU',c,'RU+'+c,'RU+US','BY','IN','UA','BR','RU+BY']):
  key=(c,p,'basic',0)
  if key not in cases:cases.append(key)
for c in ['DE','LT','AU','CA','NZ','US','GB']:cases.append((c,'RU','monthly',0))
for c in ['AU','CA']:cases.append((c,'RU','home',1))
for c in ['LT','DE','PL','ES','BE','SE']:cases.append((c,'RU','change',0))
cases.extend([('LT','RU','836',0),('DE','DE+RU','840',0),('LT','LT','846',1)])
if '--smoke' in sys.argv:cases=[k for k in cases if k[2]!='basic' or k[1]=='RU' and k[0] in ['DE','LT','US','CA','GB','AU','NZ']]
focus='--focus' in sys.argv
smoke='--smoke' in sys.argv
if focus or '--ru-by' in sys.argv:cases=[]
for c in states:
 if not focus:
  cases.extend((c,p,main_mode(c),0) for p in passports)
 if c in matrix['EU'] and (c in ['LT','PL','CY'] or not (focus or smoke)):
  for passport in ('RU','BY'):
   for status in ('temporary','permanent','none','citizen'):
    cases.append((c,passport+('+'+c if status=='citizen' else ''),'permit-'+status,0))
if region_mode:
 cases=[(c,p,main_mode(c) if c in states else 'basic',0) for c in sorted(region_units) for p in ['RU','BY']]
 cases.extend(('AE',p,'basic',0) for p in sorted(region_units))
cases=list(dict.fromkeys(cases))
from rendered import profile,expected,check,exclude,high
out=Path(os.environ['QA_OUT']) if os.environ.get('QA_OUT') else None
def example(c,p,mode,h):
 v=profile(c,p,region_units[c] if region_mode else units[c],keyboard=True,housing=h)
 if mode in ('836','840'):v.update(high,until=25)
 if mode=='846':v.update(capital=432000,until=0,duration=60,currency='USD',net=0)
 if mode=='monthly':v.update(capital=3000)
 if mode in ['permit-permanent','permit-none']:v['permit']=mode[7:]
 return v
vs=[example(*c) for c in cases]
plans=expected(vs)
results=[];errors=[];js=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which("chromium"))
 ctx=b.new_context(viewport=dict(width=390,height=844),locale='ru-RU',is_mobile=True,has_touch=True)
 install_fixture(ctx)
 pg=ctx.new_page();pg.on('pageerror',lambda e:js.append(str(e)))
 pg.set_default_timeout(3900);pg.goto(site,timeout=30000)
 for i,(case,v,e) in enumerate(zip(cases,vs,plans)):
  c,p,mode,h=case
  try:
   z=check(pg,v,e)
   if mode=='change':exclude(pg,z)
   if p in ['RU','BY'] and mode in ['basic','permit-temporary','permit-permanent']:
    ok=(c in matrix['EU'] and not (p=='BY' and c=='BE')) or c in ['US','AU','AE','QA','CH']
    assert bool(z['orders'])==ok,(case,z['stop'])
   if not e['stop'] and mode not in ['836','840','846']:assert z['mix']==[80,17.5,2.5]
   results.append(dict(c=c,p=p,mode=mode,h=h,**e))
   if i%50==0:print(i,case,flush=True)
  except Exception as exc:
   print(case,str(exc)[:460],flush=True);errors.append(case)
   if out:(out/'error.txt').write_text(traceback.format_exc())
   if len(errors)>=4:break
   pg.reload(timeout=30000)
 b.close()
if out:
 stem='regional-' if region_mode else ''
 (out/(stem+'checkout.json')).write_text(json.dumps(results,ensure_ascii=False))
 (out/(stem+'checkout-errors.json')).write_text(json.dumps([errors,js],ensure_ascii=False))
print('UI profiles',len(cases),'passed',len(results),'plans',sum(bool(x['orders']) for x in results),'stops',sum(bool(x['stop']) for x in results),errors,js[:2])
assert len(results)==len(cases) and not errors and not js

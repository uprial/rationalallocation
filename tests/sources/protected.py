"""Contract-specific registers, fund and distribution evidence."""
from web_fetch import public_document
import os,sys,subprocess,json,concurrent.futures,hashlib
from pathlib import Path
from lxml import html
base=Path(__file__).parent
live='--replay' not in sys.argv
cache=None if live else Path(sys.argv[2])
def node(expr):
 return json.loads(subprocess.check_output(['node','-e','console.log(JSON.stringify('+expr+'))'],cwd=base.parents[1]))
def registry(area):
 args=[] if live else ['--replay',str(cache/area)]
 subprocess.run([sys.executable,'-B',str(base/('registry_'+area+'.py')),*args],check=True)
d=node("require('./dist/registry').d")
from urllib.parse import urljoin,parse_qs,urlsplit
routes=node("require('./dist/registry').intl")
groups=json.loads((base.parent/'fixtures/international.json').read_text())
expected={routes[iso]:(name,code,branch) for branch,partners in groups.items() for iso,(code,name) in partners.items()}
assert len(expected)==len(routes)==sum(map(len,groups.values()))
def get(k):
 url=d[k]
 b=public_document(['curl','-fsSL','--max-time','35','--retry','2','--proto','=https','--proto-redir','=https',url]) if live else (cache/'evidence'/(k+'.web')).read_bytes()
 tree=html.fromstring(b,parser=html.HTMLParser(encoding='UTF-8'))
 s=' '.join(tree.text_content().split())
 for label in terms[k]:assert label.lower() in s.lower(),(k,label)
 if k=='schwabint':
  options={r.text_content().strip():urljoin(url,r.get('value')) for r in tree.xpath('//option[@value]')}
  for key,(name,code,branch) in expected.items():
   assert options[name]==d[key],(name,options[name])
   u=urlsplit(d[key])
   assert u.path.endswith('/open-account') and parse_qs(u.query)==dict(country=[code],branchCode=[branch])
 if k in expected:
  name,code,branch=expected[k]
  state=json.loads(tree.xpath('//script[@data-drupal-selector="drupal-settings-json"]/text()')[0])
  assert state['path']['currentQuery']==dict(country=code,branchCode=branch),name
 return k,dict(url=url,sha256=hashlib.sha256(b).hexdigest())
terms={'vgt':['VT-Vanguard','Total World Stock ETF'],'vgb':['BND-Vanguard','Total Bond Market ETF'],'vgi':['VTI-Vanguard','Total Stock Market ETF'],'vgx':['VXUS-Vanguard','Total International Stock ETF'],
 'schwabint':['Open an Account'],'schwabint1':['All listed ETFs traded on U.S. exchanges','U.S. ETF investments'],'sg':['SIPC','500,000'],'icf':['Investor compensation schemes']}
terms['schwabexp']=['U.S. citizen living abroad','ETFs','U.S. expatriates']
terms['hkTrade']=['All listed ETFs traded on U.S. exchange','US$0 per trade online']
terms['hkCustody']=['Charles Schwab & Co., Inc.','SIPC','custodian for your securities account']
terms['hkPrice']=['Listed Stocks','US$0']
terms['hkOne']=['no fees to open or maintain your account']
terms['hkWire']=['Send U.S. dollars by value-dated authenticated wire transfer']
terms['hkExpat']=['U.S. citizen living abroad']
terms['drivewealth']=['DriveWealth is a member of the Securities Investor Protection Corporation','500,000','250,000']
for k in expected:
 terms[k]=['Open a Schwab account','There is no minimum to open']
 if expected[k][2]!='HI':terms[k]+=['Tax ID number if you', 'U.S. citizen']
with concurrent.futures.ThreadPoolExecutor(5) as pool:
 jobs=[pool.submit(registry,r) for r in ['us','eu','lt']]
 result=dict(pool.map(get,terms))
 for j in jobs:j.result()
if os.environ.get('QA_OUT'):(Path(os.environ['QA_OUT'])/'intl.json').write_text(json.dumps(result,indent=2))
print('Checked',len(result),'fund, account and scheme references')

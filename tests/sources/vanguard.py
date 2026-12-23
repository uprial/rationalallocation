from web_fetch import public_document
from pathlib import Path
from hashlib import sha256
import json
# Codes are 1-based for the two original questionnaires, zero-based for RA selections.
# RA: years, duration, income, loss band, reaction, experience, bond reaction
import os,subprocess,shutil,tempfile,sys
fixture = Path(__file__).resolve().parents[1] / 'fixtures' / 'originals.json'
gold = json.loads(fixture.read_text(encoding='utf-8'))
cases=[(p['title'],p['answers'],p['vg'],p['sc']) for p in gold['profiles']]
if sys.argv[1:] == ['--fixtures-only']:
 assert len(cases) == 12 and all(len(vg)==11 and len(sc)==7 for _,_,vg,sc in cases)
 print('R62: loaded the 12 original profiles without network access')
 sys.exit(0)
from playwright.sync_api import sync_playwright
urls={'vg': 'https://investor.vanguard.com/tools-calculators/investor-questionnaire/questions', 'vresult': 'https://investor.vanguard.com/tools-calculators/investor-questionnaire/your-results', 'vjs3': 'https://investor.vanguard.com/etc.clientlibs/tools-site/clientlibs/clientlib-dependencies.min.ACSHASHd41d8cd98f00b204e9800998ecf8427e.js', 'vjs4': 'https://investor.vanguard.com/etc.clientlibs/clientlibs/granite/jquery.min.ACSHASHcee8557e8779d371fe722bbcdd3b3eb7.js', 'vjs5': 'https://investor.vanguard.com/etc.clientlibs/clientlibs/granite/utils.min.ACSHASH899004cc02c33efc1f6694b1aee587fd.js', 'vjs6': 'https://investor.vanguard.com/etc.clientlibs/tools-site/clientlibs/clientlib-angular.min.ACSHASH4b66349cc016d331cd277581b01b68d5.js', 'vjs7': 'https://investor.vanguard.com/etc.clientlibs/tools-site/clientlibs/clientlib-site.min.ACSHASH14a9286d5a413829c261e321b0874be7.js', 'vjs8': 'https://investor.vanguard.com/etc.clientlibs/vanguard-retail-common/clientlibs/clientlib-site.min.ACSHASH5716489d6884e21eeddf4244f4642415.js', 'vjs9': 'https://investor.vanguard.com/etc.clientlibs/core/wcm/components/commons/site/clientlibs/container.min.ACSHASH0a6aff292f5cc42142779cde92054524.js', 'vjs10': 'https://investor.vanguard.com/etc.clientlibs/clientlibs/granite/jquery/granite/csrf.min.ACSHASH652a558c3774088b61b0530c184710d1.js', 'vjs11': 'https://investor.vanguard.com/etc.clientlibs/vanguard-retail-common/clientlibs/clientlib-base.min.ACSHASH5065b7e84bea5f446e2bf159ee3cfae1.js', 'vjs12': 'https://investor.vanguard.com/etc.clientlibs/core/wcm/components/commons/datalayer/v1/clientlibs/core.wcm.components.commons.datalayer.v1.min.ACSHASH70264651675213ed7f7cc5a02a00f621.js'}
cache=tempfile.TemporaryDirectory()
root=Path(os.environ.get('VG_FILES',cache.name))
def path(n):return root/(n+'.web')
names=list(urls)
for n in names:
 if not path(n).exists():path(n).write_bytes(public_document(['curl','-fsSL','--max-time','45',urls[n]]))
 if n in gold['sources'] and gold['sources'][n][1]!=sha256(path(n).read_bytes()).hexdigest():
  print('Source has changed, verify order and wording:',n)
assert sha256(path('vjs7').read_bytes()).hexdigest()==gold['sources']['vjs7'][1], 'Review changed Vanguard script before replay'
def route(r):
 n=next((k for k in names if urls[k]==r.request.url.split('?')[0]),None)
 if n:r.fulfill(path=path(n),content_type='text/javascript' if n.startswith('vjs') else 'text/html; charset=utf-8')
 else:r.abort()
out=[]
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=shutil.which('chromium'))
 for title,a,v,s in cases:
  t=b.new_page()
  t.route('**/*',route)
  # Unrelated header analytics are deliberately not served.
  t.set_default_timeout(3900)
  t.goto(urls['vg'])
  t.wait_for_function("document.querySelector('.js-question-0')")
  for i,num in enumerate(v):
   t.locator(f'[name="flexRadioDefault-{i+1}"]').nth(int(num)-1).evaluate('x=>x.click()')
   t.locator(f'.js-question-{i} .js-next').first.evaluate('x=>x.click()')
  for cl in ['.js-stocks','.js-bonds']:
   t.locator(cl).first.evaluate("""x=>{x.value='0'; x.dispatchEvent(new Event('input',{bubbles:true}))}""")
  assert int(t.evaluate('localStorage.suggestedAllocation'))==gold['profiles'][len(out)]['originalScore']
  t.locator('.js-result').first.evaluate('x=>x.click()')
  t.wait_for_url('**/your-results')
  t.wait_for_function("document.querySelector('.suggested-allocation-bar-stats .stocks')?.textContent.includes('%')")
  alloc=[int(t.locator('.suggested-allocation-bar-stats .'+k).first.text_content().strip().strip('%')) for k in ['stocks','bonds','short-term-reserves']]
  assert sum(alloc)==100
  assert alloc==gold["profiles"][len(out)]["vanguard"],title
  print(title,alloc,flush=True)
  out.append(dict(title=title,answers=a,vg=v,sc=s,vanguard=alloc))
  t.close()
 b.close()

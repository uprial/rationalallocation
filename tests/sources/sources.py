"""Public pages only. A country list is never sufficient evidence of personal eligibility."""
from pathlib import Path
import concurrent.futures,datetime,hashlib,json,os,re,subprocess,sys
from lxml import html
from ir import parse
import product_checks
root=Path(__file__).resolve().parent
import tempfile
sys.path.insert(0,str(root.parents[1]/'scripts'))
from build import assemble
_work=tempfile.TemporaryDirectory()
_src=Path(_work.name)
(_src/'dist').mkdir()
assemble(_src/'dist',full=True)
def read(n):return json.loads((root.parent/'fixtures'/(n+'.json')).read_text())
def js(expr):
 return json.loads(subprocess.check_output(['node','-e',"console.log(JSON.stringify("+expr+"))"],cwd=_src))
refs=js("require('./dist/catalog').refs")
listings=js("require('./dist/catalog').listings")
reviews=js("require('./dist/review').reviewedProducts")
markets=js("require('./dist/portfolio').markets")
refs.update({k:v for k,v in js("require('./dist/registry').d").items() if k in ('vgtrade','vgstart','lyFund','lyScheme')})
geo=read('residence')
snap=read('instruments')
ranks=read('ir-source')
def regional(key,field):
 prefix=markets[key][field]
 return {prefix+c for c in ('AU','NZ')} if key=='STK' else {prefix}
market_links=set().union(*(regional(k,f) for k in markets for f in ('country','market')))
urls={k:refs[k] for k in market_links|{'hlr','ingb','td','ruact','byact','t212s','ibIreland','schcust','schprot','fws','fwraB','sebsec','sebetf'}}
lightyear=js("require('./dist/review').lightyear")
for k in ['lyMarkets','lyBE','lyLT','lyLTEligibility','lyLTTerms',*('lyLT'+t for t in lightyear),'lyLicence','lyEFSA','lyScheme','lyFund','vaguissuer','vagsissuer',*('ly'+t for t in lightyear)]:
 urls[k]=refs[k]
urls.update({v['key']:refs[v['key']] for v in reviews.values()})
for f in listings.values():
 for field in ('proof','quote'):
  if f.get(field):urls[f[field]]=refs[f[field]]
urls['irview']=js("require('./dist/accounts').accountBook.matrixUrl")
urls['cyaccount']=js("require('./dist/accounts').accountBook.banks.CY[0][1]")
urls['t212etf']='https://www.trading212.com/trading-instruments/invest'
contracts=read('ibkr')
offers=js("require('./dist/review').regionalOffers")
quotes=js("require('./dist/review').quotePages")
requests=product_checks.add_requests(urls,refs,contracts,quotes)
cache=Path(sys.argv[2]) if len(sys.argv)==3 and sys.argv[1]=='--replay' else None
def get(k):
 if cache:return (cache/(k+'.web')).read_bytes()
 data=['-H','Content-Type: application/json','-d',json.dumps(requests[k],separators=(',',':'))] if k in requests else []
 return subprocess.check_output(['curl','-fsSL',*data,'--proto','=https','--proto-redir','=https','--max-time','38','--retry','2','--retry-delay','1','--max-filesize','18000000',urls[k]])
raw={};errors=[]
with concurrent.futures.ThreadPoolExecutor(7) as ex:
 futures={ex.submit(get,k):k for k in sorted(urls)}
 for f in concurrent.futures.as_completed(futures):
  k=futures[f]
  try:raw[k]=f.result()
  except Exception as e:errors.append((k,str(e)))
if errors:raise RuntimeError(errors)
def tree(k):return html.fromstring(raw[k],parser=html.HTMLParser(encoding='UTF-8'))
def text(k):
 if raw[k].startswith(b'%PDF-'):
  return ' '.join(subprocess.check_output(['pdftotext','-layout','-','-'],input=raw[k]).decode().split())
 h=tree(k)
 for t in h.xpath('//style|//script|//svg'):t.drop_tree()
 return ' '.join(' '.join(h.itertext()).split())
def check(k,terms,body=None):
 if body is None:body=text(k)
 missing=[s for s in terms if s.casefold() not in body.casefold()]
 if missing:errors.append((k,missing))
# Test 18. Compare actual column meanings, order, and citizenship vetoes, not a document hash.
assert parse(raw['irview'],raw['matrixIR'])==ranks,'IR sheet changed. Review all affected priorities before publishing.'
# 10. Detect added and removed regions and changes in the entity serving a location.
countryList={''.join(x.itertext()).strip() for x in tree('ib').xpath('//div[@class="col-12 col-md-4"]/p')}
expected=set(geo['ib'].values())
assert countryList==expected,('IBKR geography',countryList^expected)
entities=[[c.text_content().strip() for c in t.xpath('.//td') if c.text_content().strip()] for t in tree('t212').xpath('//table')]
assert entities==read('t212-regions')['entities'],'T212 entity or location changed'
assert set(geo['t212'])==set(read('t212-regions')['codes'])
# Require substantive content. Redirects to marketing or sign-in pages cannot verify a listing.
tokens={
 'hlstart':['Be a UK resident for tax purposes'],'tdcash':['TD Direct Investing','temporary'], 'ingdepot':['Direkt-Depot'],
 'lyEligibility':['Belgium','tax resident or citizen of the United States'],
 'lyTerms':['What ETFs does Lightyear offer?','exchange-traded funds'],
 'stakeOpenNZ':['Be a New Zealand resident','valid visa','certified copy of an overseas passport','bank account in your name'],
 'stakeOpenAU':['Australian residential address','Australian resident for tax purposes'],
 'stakeTermsNZ':['DriveWealth, LLC','US brokerage account with DriveWealth','SIPC'],
 'stakeTermsAU':['means DriveWealth, LLC','US brokerage account with the US Broker-Dealer','SIPC'],
 'vgstart':['Vanguard Brokerage Account'],'vgtrade':['Vanguard Brokerage Account','ETF'],'sc65':['resident in Germany, Austria, Italy, Spain','Netherlands','US person','SEPA'],'sc533':['Xetra'],
 'ltb':['Swedbank, AB','legally resides'],'swab':['Germany (Xetra)'],'sebacc':['foreign national','residence permit in Lithuania'],
 'sebprice':['Germany, XETRA'],'sebsec':['AB SEB Bankas'],'sebetf':['ETF'],'cyaccount':['Bank of Cyprus','Non EU citizens'],
 't212c':['Markets Ltd','398/21'],'t212s':['custody partners','Interactive Brokers','New York Mellon'],
 'ibIreland':['custodies certain','Interactive Brokers LLC'],'schcust':['Charles Schwab & Co.'],'schprot':['Charles Schwab & Co.'],
 'schwabintl':['Open an Account','Schwab'],'sh':['Sharesies'],'shnz':['ETF'],'bolero':['Bolero','Tarifs'],'bolmarket':['Bolero','Marchés'],
 'ingb':['Girokonto'],'ingx':['Xetra'],'dr':['Depot'],'hlr':['Fund and Share Account'],'ukconv':['ETFs'],'fidaccount':['Fidelity','Open an Account'],
 'fidp':['Fidelity','ETF'],'schus':['Brokerage Account'],'sch':['ETF','Schwab'],'schwabetf':['ETF','Schwab'],'can':['Questrade','ETF'],
 'td':['Direct Investing','ETF'],'au':['CommSec','ETF'],'ibfee':['Interactive Brokers','Stocks'],'course':['VWRA'],'fwraB':['FWRA','IE000716YHJ7']}
for k,t in tokens.items():check(k,t)
# Verify the same exact listing AND execution venue; a repeated ticker is insufficient.
for key,terms in {
 'lyFund':['Lightyear Europe AS'],
 'lyScheme':['20,000 EUR','Estonian Investor Protection Sectoral Fund'],
 'lyLicence':['4.1-1/31','Lightyear Europe AS'],
 'lyEFSA':['Lightyear Europe AS','Estonian investment firms'],
 'lyLT':['Lightyear Europe AS','Estonia','providing services in the Republic of Lithuania without a branch'],
 'lyLTEligibility':['Lietuva','JAV mokesčių rezidentas ar pilietis','Lightyear Europe AS'],
 'lyLTTerms':['ETF','Lightyear Europe AS'],
 'lyBE':['Lightyear Europe AS','Estonia','Execution of orders','Safekeeping'],
 'lyMarkets':['Lightyear Europe AS List of Execution Venues and Brokers','Tradegate Exchange','Lightyear U.K. Ltd'],
 'vaguissuer':['IE00BG47KJ78','USD Hedged Accumulating'],
 'vagsissuer':['IE00BG47K971','GBP Hedged Accumulating'],
}.items():check(key,terms)
# The national register must include order execution (A2) and custody (B1).
authority=tree('lyLT')
for instrument in ('C1','C3'):
 for col in (2,10):
  assert authority.xpath(f'//tr[th/a[text()="{instrument}"]]/td[{col}]//em[contains(@class,"fa-check")]'),(instrument,col)
for prefix_key in ['ly','lyLT']:
 for ticker,expected_route in lightyear.items():
  page=raw[prefix_key+ticker].decode().replace(chr(92)+'"', '"')
  prefix='"instrument":'
  record=json.JSONDecoder().raw_decode(page, page.index(prefix)+len(prefix))[0]
  assert record['issueType']=='ETF',ticker
  assert [record[field] for field in ('id','isin','symbol','currency','mic','executionMic')]==expected_route,ticker
  assert [listings[ticker][field] for field in ('isin','ticker','ccy')]==expected_route[1:4],ticker
check('fws',['FTSE All-World Index','IE000716YHJ7'],raw['fws'].decode())
assert market_links<=set(tokens)|{'matrixIR','ib','t212'}
# 9. Two checks for each T212 ETF: human-readable listing and exact record in the public product list.
# Keep each exception attached to its own article in the cited EU consolidations.
for law,articles in [('ruact',['5e','5f']),('byact',['1x','1y'])]:
 body=text(law)
 for art in articles:
  article=body.split('Article '+art+' ',1)[1].split('Article ',1)[0]
  assert ('central securities depositories' if art in ('1x','5e') else 'prohibited to sell') in article,art
  clause=article.split('Paragraph 1 shall not apply to nationals of a Member State',1)[1]
  assert 'temporary or permanent residence permit in a Member State' in clause,art
  for term in ('European Economic Area','Switzerland'):
   assert (term in clause)==(art!='1x'),(law,art,term)

source=raw['t212etf'].decode()
start=source.index('[',source.index('"instruments":['))
products=json.JSONDecoder().raw_decode(source,start)[0]
stats={'lightyear':len(lightyear),'card':0,'quote':0,'brokerISIN':0}
exchanges={'Euronext Amsterdam':[57,164],'SIX Swiss Exchange':[158],'Borsa Italiana':[75],'Deutsche Börse Xetra':[166],'Euronext Paris':[162],'London Stock Exchange':[70,154]}
def listed(products,x):
 return sum(1 for r in products if r.get('isin')==x['id'] and r.get('currency')==x['ccy']
            and r.get('shortName')==x['code'] and r.get('exchangeId') in exchanges[x['venue']]
            and r.get('type')=='ETF' and r.get('dealerExclusions')==[])==1
# R25. A neighbouring ETF must never supply a missing venue or empty restriction list.
sample=snap['IBGS_AS']
row=dict(isin=sample['id'],currency=sample['ccy'],shortName=sample['code'],exchangeId=57,type='ETF',dealerExclusions=[])
for mismatch in [dict(dealerExclusions=['T212CY']),dict(exchangeId=70),dict(type='STOCK'),dict(currency='GBP')]:
 rows=[dict(row,**mismatch),dict(row,isin='OTHER')]
 assert not listed(rows,sample),mismatch
assert listed([row],sample) and not listed([row,row],sample)
for code,x in snap.items():
 f=listings[code]
 if x['catalogue']:
  key=f['proof']
  assert refs[key]==x['source']
  check(key,[x['venue'],x['code']+' ETF',x['id']])
  if not listed(products,x):
   errors.append((key,'missing, restricted or changed venue'))
  stats['card']+=1
 if x['quote']:
  key=f['quote']
  assert refs[key]==x['quote']
  if not text(key).startswith(x['code']+' - ') or 'ETF' not in text(key)[:180]:errors.append((code,'Fidelity quote'))
  stats['quote']+=1
for broker,record in reviews.items():
 k=record['key']
 check(k,record['ids'],raw[k].decode())
 stats['brokerISIN']+=len(record['ids'])
stats.update(product_checks.verify(raw,tree,text,check,urls,requests,contracts,listings,offers,quotes))
providers=list(dict.fromkeys(['T212','FID','STK','LY',*reviews,'IB','SEB','TD','SCH']))
report={'source':'replay' if cache else 'https','utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'stats':stats,
 'brokers':len(markets),'ib':len(expected),'t212':len(geo['t212']),'directProviders':providers,'comparisonProviders':['SC'],
 'withoutDirectProductProof':sorted(set(markets)-set(providers)),
 'sources':{k:{'url':u,'query':requests.get(k),'sha256':hashlib.sha256(raw[k]).hexdigest()} for k,u in sorted(urls.items())},'errors':errors}
if os.environ.get('QA_OUT'):(Path(os.environ['QA_OUT'])/'sources.json').write_text(json.dumps(report,ensure_ascii=False,indent=1))
if errors:raise RuntimeError(errors)
print('9/10/14/18 Public evidence',report['source'],len(urls),'pages',stats,'IBKR',len(expected),'Trading 212',len(geo['t212']))
extra=['--replay',str(cache.parent)] if cache else []
subprocess.run([sys.executable,'-B',str(root/'protected.py'),*extra],check=True)
if not cache:
 subprocess.run([sys.executable,'-B',str(root/'tier0_source.py')],check=True)

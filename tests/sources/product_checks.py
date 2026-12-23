"""Public product records. Market membership and account authorization are separate."""
from urllib.parse import parse_qs,urlsplit
import json

def add_requests(urls,refs,contracts,quotes):
 for key in ('aepeg','tdlist','dkbsavings','ingfunds','seblist','sebVWCE','sebEUNA'):
  urls[key]=refs[key]
 for c in ('DE','AT','FR','ES','NL','IT'):urls['etm'+c]=refs['etm'+c]
 for k in ('stakeIdAU','stakeLendNZ','stakeLendAU'):urls[k]=refs[k]
 for broker,ids in quotes.items():
  if broker=='STK':
   for region in ('AU','NZ'):
    for code in ids:
     key=broker+region+code
     urls[key]=refs[key]
   continue
  for code in ids:
   key=broker+code
   urls[key]=refs[key]
   if broker=='SCH':urls['wall'+key]=refs['wall'+key]
 base='https://www.interactivebrokers.com/'
 ids=sorted({r['conid'] for r in contracts.values()})
 urls['ibcontracts']=base+'portal.proxy/v1/mkt/trsrv/secdef?conids='+','.join(map(str,ids))
 # Read-only search form on the broker's Products page. VT has over 100 symbol matches.
 requests={}
 for symbol in sorted({r['symbol'] for r in contracts.values()}):
  for page in ([1,2] if symbol=='VT' else [1]):
   key=f'ibproduct_{symbol}_{page}'
   urls[key]=base+'webrest/search/products-by-filters'
   requests[key]=dict(domain='com',newProduct='all',pageNumber=page,pageSize=100,productCountry=[],
                      productSymbol=symbol,productType=['ETF'],sortDirection='asc',sortField='symbol')
 return requests

def complete_contracts(rows,lookup):
 # Intermittent IBCID placeholders are not contracts. Only these rows can
 # be re-requested. A conflicting positive result must fail the checks below.
 ids=[r['conid'] for r in rows if r.get('assetClass')=='unknown' and r.get('error')=='no contract found']
 if not ids:return rows
 assert all(type(i) is int and i>0 for i in ids) and len(ids)==len(set(ids))
 fresh=lookup(sorted(ids))
 assert sorted(r['conid'] for r in fresh)==sorted(ids),('Incomplete IBKR response',ids)
 assert all(not r.get('error') and all(r.get(k) for k in ('ticker','type','currency','listingExchange','allExchanges'))
            for r in fresh),('No matching IBKR contract',ids)
 index={r['conid']:r for r in fresh}
 return [index.get(r['conid'],r) for r in rows]

def verify(raw,tree,text,check,urls,requests,contracts,listings,offers,quotes,get):
 check('aepeg',['UAE Dirham peg to the US Dollar'])
 # Join by conid. A global symbol or another listing of the same share class is insufficient.
 codes={'Deutsche Börse Xetra':['IBIS','IBIS2'],'London Stock Exchange':['LSEETF'],
        'Euronext Paris':['SBF'],'Borsa Italiana':['BVME.ETF'],'SIX Swiss Exchange':['EBS'],
        'NYSE Arca':['ARCA'],'Nasdaq':['NASDAQ'],'NYSE':['NYSE'],'Toronto Stock Exchange':['TSE'],
        'Nasdaq Stockholm':['SFB'],'Warsaw Stock Exchange':['WSE'],'ASX':['ASX'],'Euronext Amsterdam':['AEB']}
 rows=json.loads(raw['ibcontracts'])['secdef']
 assert len(rows)==len(set(r['conid'] for r in contracts.values()))==55
 def regional(ids):
  # Same public IBKR contract service. Registered entity and residence
  # verification remain independent of this instrument-only endpoint.
  key='ibcontractsRegional'
  urls[key]='https://www.interactivebrokers.co.uk/portal.proxy/v1/mkt/trsrv/secdef?conids='+','.join(map(str,ids))
  raw[key]=get(key)
  return json.loads(raw[key])['secdef']
 assert len({r['conid'] for r in rows})==len(rows)
 rows=complete_contracts(rows,regional)
 products=set()
 for key,q in requests.items():
  for r in json.loads(raw[key])['products']:
   if r['type']=='ETF' and r['symbol']==q['productSymbol']:
    products.add((r['conid'],r['isin'],r['symbol'],r['currency']))
 for code,x in contracts.items():
  f=listings[code]
  assert x['exchange'] in codes[f['venue']] and x['isin']==f['isin'],code
  assert x['currency']==('GBP' if f['ccy']=='GBX' else f['ccy']),code
  assert (x['conid'],x['isin'],x['symbol'],x['currency']) in products,code
  r,=[r for r in rows if r['conid']==x['conid']]
  assert (r['type'],r['ticker'],r['currency'],r['listingExchange'])==('ETF',x['symbol'],x['currency'],x['primary']),code
  assert x['exchange'] in r['allExchanges'].split(','),code
 # The offer panel uses local identifiers and can use a ticker other than the Xetra ticker.
 providers=dict(DE='96',AT='108',FR='105',ES='106',IT='107',NL='111')
 for c,provider in providers.items():
  key='etm'+c
  t=tree(key)
  assert t.xpath('//link[@rel="canonical"]/@href')==[urls[key]]
  assert 'Scalable Capital' in t.xpath('//title/text()')[0]
  found=set()
  for r in t.xpath('//table[@id="etflistTable"]//tr[td]'):
   isin=r.xpath('./td[2]/text()')
   if not isin or isin[0] not in offers['SC']['ids']:continue
   for a in r.xpath('./td/a[@href]'):
    link=urlsplit(a.get('href'))
    if not link.path.endswith('/bank-transfer'):continue
    opt=parse_qs(link.query)
    if (opt.get('type')==['BUY'] and opt.get('custodianId')==[provider]
        and opt.get('isin')==[isin[0]] and 'ScalableCapital' in a.get('onclick','')):
     found.add(isin[0])
  assert found==set(offers['SC']['ids']),(c,found)
 assert {r['isin'] for r in json.loads(raw['ingfunds']) if r['assetClass']=='ETF' and r['productUrl'].endswith(r['isin'])}==set(offers['ING']['ids'])
 check('dkbsavings',offers['DKB']['ids'])
 links=tree('seblist').xpath('//a/@href')
 for isin in offers['SEB']['ids']:
  assert any(url.lower().endswith('/xetr_'+isin.lower()+'.pdf') for url in links),isin
 for code in ('VWCE','EUNA'):check('seb'+code,[listings[code]['isin'],'Vokietija, Xetra birža','Pirkimo komisiniai'])
 for code in quotes['HL']:
  record=json.loads(tree('HL'+code).xpath('//script[@id="__NEXT_DATA__"]/text()')[0])['props']['pageProps']['investmentDetails']
  f=listings[code]
  assert record['internetTradable'] is True and record['exchange']['iso_code']=='LSE',code
  assert (record['epicCode'],record['isin'],record['currency'])==(f['ticker'],f['isin'],f['ccy']),code
 check('stakeIdAU',['Passport (Australian or international)'])
 check('stakeLendNZ',['Risk associated with loss of SIPC protection','Turn off Stock Lending'])
 check('stakeLendAU',['Stock Lending settings','opt out'])
 for region in ('NZ','AU'):
  for code in quotes['STK']:
   key='STK'+region+code
   url='https://hellostake.com/'+region.lower()+'/invest/wall-st/stocks/'+code.lower()
   assert urls[key]==url and tree(key).xpath('//link[@rel="canonical"]/@href')==[url]
   assert listings[code]['ticker']==code and listings[code]['ccy']=='USD' and code in quotes['SCH']
   check(key,[code+' Stock Price Today','allows you to buy '+code+' shares'])
 assert set(quotes['HAPI'])=={'VT','VTI','BND','EWG','EWU','SGOV','VXUS'}
 for code in quotes['HAPI']:
  k='HAPI'+code
  assert urls[k]=='https://hapi.trade/en/stock/'+code
  f=listings[code]
  assert f['ticker']==code and f['ccy']=='USD' and f['isin'].startswith('US')
  label='Vanguard' if code in ('VT','VTI','VXUS','BND') else 'iShares'
  check(k,[code+' '+label,'This ETF is listed on the '+f['venue'].replace(' ','')+' stock exchange','Sign Up To Buy'])
 for code in quotes['SCH']:
  key='SCH'+code
  assert urls['wall'+key] in [u.split('#',1)[0] for u in tree(key).xpath('//iframe/@src')],code
  check('wall'+key,[code+' Summary',code+' : '+listings[code]['venue']+' Last Price','ETF Report Card'])
 check('tdlist',['TD Direct Investing Commission-Free Exchange Traded Funds (ETFs)',
  'Vanguard FTSE Canada All Cap Index ETF VCN CAN Vanguard','Vanguard FTSE Global All Cap ex Canada Index ETF VXC CAN Vanguard'])
 return {'ibkrListings':len(contracts),'ibkrContracts':len(rows),'scalableCountryISINs':len(providers)*len(offers['SC']['ids']),
         'ing':len(offers['ING']['ids']),'dkbSavings':len(offers['DKB']['ids']),'sebXetra':len(offers['SEB']['ids']),
         'hapiOffers':len(quotes['HAPI']),'stakeOffers':2*len(quotes['STK']),'schwabQuotes':len(quotes['SCH']),'hlListings':len(quotes['HL']),'td':2}

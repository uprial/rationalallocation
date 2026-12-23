"""Public eligibility, compensation schemes and broker-specific evidence. No accounts or orders."""
from web_fetch import public_document
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json,re,subprocess
from lxml import html

root=Path(__file__).resolve().parents[2]
read=lambda p: json.loads((root/p).read_text())
proof=read('data/research/review-2026-12.json')
directory={k:v for t in read('data/sources/index.json').values() for k,v in t.items()}
lookup=lambda url: directory[url[1:]] if url.startswith('$') else url
data=json.loads(subprocess.check_output(['node','-e',"""
const {profile}=require('./tests/change/support.cjs'),{accessFor,offer,register}=require('./dist/portfolio');
const {listings}=require('./dist/catalog');
const book=(k,c)=>{const v=profile(c),x=accessFor(v);return Object.fromEntries(Object.entries(listings).filter(([id])=>offer(v,x,k,id)))};
console.log(JSON.stringify({ing:book('ING','DE'),hl:book('HL','GB'),td:book('TD','CA'),mutual:Object.values(register.mutual).filter(f=>f.isin?.startsWith('GB'))}));
"""],cwd=root))
assert list(map(len,data.values()))==[13,8,4,4]
urls={k:lookup(row['url']) for country in ('hl','ca') for k,row in proof[country].items()}
urls['edb']=directory['edbregister']
for name,r in data['ing'].items():
    isin=r['isin']
    assert r['venue']=='Deutsche Börse Xetra' and r['ccy']=='EUR'
    rootapi='https://component-api.wertpapiere.ing.de/api/v1/'
    query=rootapi+'instrument-header?isinOrSearchTerm='+isin+'&isKnownIsin=true&'
    urls[name+'H']=query+'includeAvailableExchanges=true'
    urls[name+'X']=query+'exchangeCode=DBEF&includeAvailableExchanges=true'
    urls[name+'B']=rootapi+'components/localheader/'+isin
for r in data['mutual']:
    urls[r['isin']]=r['url']
    urls[r['isin']+'kid']=proof['funds'][r['isin']]['kiid']
for s in data['hl']:urls[s]=directory['HL'+s]
for s,r in data['td'].items():urls[s]=directory[r['src']]
def fetch(k):
    return k,public_document(['curl','-fsSL','--compressed','--proto','=https','--proto-redir','=https','--retry','2',
        '--max-time','38','--max-filesize','18000000',urls[k]])
with ThreadPoolExecutor(5) as pool:
    raw=dict(pool.map(fetch,urls))
def tree(k):
    t=html.fromstring(raw[k],parser=html.HTMLParser(encoding='UTF-8'))
    for tag in t.xpath('//script|//style|//svg|//noscript'):tag.drop_tree()
    return t
def norm(s):return re.sub(r'\s+','',s).casefold()
def text(k):
    if raw[k].startswith(b'%PDF'):
        return norm(subprocess.check_output(['pdftotext','-raw','-','-'],input=raw[k]).decode())
    return norm(tree(k).text_content())
for country in ('hl','ca'):
    for k,row in proof[country].items():
        body=text(k)
        for t in row['terms']:assert norm(t) in body,(k,t)
assert any(x['id']==1137 and x['title']=='ING-DiBa AG' for x in json.loads(raw['edb'])['items'])
for name,r in data['ing'].items():
    h,x,b=(json.loads(raw[name+i]) for i in 'HXB')
    assert h['isin']==r['isin']==x['isin']
    assert any(o['exchangeCode']=='DBEF' and o['exchangeName']=='Xetra' and o['currencySymbol']=='EUR' for o in h['exchanges'])
    assert x['exchangeCode']=='DBEF' and x['exchangeName']=='Xetra' and x['currencySign']=='EUR'
    assert b['wkn'] in h['metaInformation'] and b['wkn'] in x['metaInformation'] and b['isBuyable'] is True,name
for r in data['mutual']:
    isin=r['isin']
    links=tree(isin).xpath('//a/@href')
    assert urls[isin+'kid'] in links and urls[isin]+'/invest' in links and any('/factsheet_pdf/sedol/'+r['ticker'] in l for l in links)
    body=text(isin)
    for t in proof['funds'][isin]['terms']:assert norm(t) in body,(isin,t)
    kid=text(isin+'kid')
    assert norm(isin) in kid and re.search(r'authorisedinthe(unitedkingdom|uk)andregulatedbythefinancialconductauthority',kid)
for s,r in data['hl'].items():
    d=json.loads(html.fromstring(raw[s]).xpath('//script[@id="__NEXT_DATA__"]')[0].text)['props']['pageProps']['investmentDetails']
    assert d['internetTradable'] and d['epicCode']==r['ticker'] and d['isin']==r['isin'] and d['currency']==r['ccy'] and d['exchange']['iso_code']=='LSE' and 98 in d['applicableProducts'],s
rows=[[norm(c.text_content()) for c in tr.xpath('./td|./th')][1:] for tr in tree('tdcom').xpath('//tr')]
for sym,r in data['td'].items():
    assert rows.count(list(map(norm,[r['name'],sym,'CAN','Vanguard'])))==1,sym
    body=text(sym)
    for t in ('CAD - Toronto Stock Exchange','ISIN:'+r['isin'],'Reuters:'+sym+'.TO'):assert norm(t) in body,(sym,t)
print('ING 13 · HL 8 ETF + 4 OEIC · TD 4 ETF. Public evidence OK',len(urls))

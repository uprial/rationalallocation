from web_fetch import public_document
import json,re,subprocess,sys,hashlib
from html import unescape
from pathlib import Path
urls={
 "sipcdb": "https://www.sipc.org/list-of-members",
 "sipcdata": "https://services.sipc.org/api/MemberList",
 "finhapi": "https://files.brokercheck.finra.org/firm/firm_311868.pdf",
 "finapex": "https://files.brokercheck.finra.org/firm/firm_13071.pdf",
 "findw": "https://files.brokercheck.finra.org/firm/firm_165429.pdf",
 "finfid": "https://files.brokercheck.finra.org/firm/firm_7784.pdf",
 "finsch": "https://files.brokercheck.finra.org/firm/firm_5393.pdf",
 "finib": "https://files.brokercheck.finra.org/firm/firm_36418.pdf",
 "vgsec": "https://files.brokercheck.finra.org/firm/firm_7452.pdf",
 "finnfs": "https://files.brokercheck.finra.org/firm/firm_13041.pdf",
 "sipcinfo": "https://www.sipc.org/for-investors/what-sipc-protects",
 "vgdisclosure": "https://investor.vanguard.com/client-benefits/brokerage-fees-commissions",
 "fprice": "https://www.fidelity.com/why-fidelity/pricing-fees",
 "ibprotect": "https://www.interactivebrokers.com/en/general/security-investor-protection.php",
 "schcust": "https://www.schwab.com/legal/account-protection",
 "faccount": "https://www.fidelity.com/trading/faqs-about-account",
 "fzero": "https://www.fidelity.com/mutual-funds/investing-ideas/index-funds",
 "fskax": "https://fundresearch.fidelity.com/mutual-funds/summary/315911693",
 "ftihx": "https://fundresearch.fidelity.com/mutual-funds/summary/31635V638",
 "fxnax": "https://fundresearch.fidelity.com/mutual-funds/summary/316146356",
 "schindex": "https://www.schwab.com/schwab-index-funds-etfs",
 "swtsx": "https://www.schwabassetmanagement.com/products/swtsx",
 "swisx": "https://www.schwabassetmanagement.com/products/swisx",
 "swagx": "https://www.schwabassetmanagement.com/products/swagx",
 "sfenx": "https://www.schwabassetmanagement.com/products/sfenx"
}
import os
output=Path(os.environ["QA_OUT"]) if os.environ.get("QA_OUT") else None
from lxml import html
base=Path(sys.argv[2]) if '--replay' in sys.argv else Path(__file__).parent
manifest={}
def raw(k):
 url=urls[k]
 if '--replay' not in sys.argv:
  b=public_document(['curl','-fsSL','--proto','=https','--proto-redir','=https','--retry','2','--max-time','38','--max-filesize','18000000',url])
 else:b=(base/(k+'.web')).read_bytes()
 manifest[k]=dict(file=k+'.web',url=url,sha256=hashlib.sha256(b).hexdigest())
 return b
def tree(k):
 h=html.fromstring(raw(k),parser=html.HTMLParser(encoding='UTF-8'))
 for node in h.xpath('//svg|//script|//style'):node.drop_tree()
 return h
def norm(doc):return ' '.join(' '.join(doc.itertext()).split())
def check(k,*terms):
 text=norm(tree(k))
 for term in terms:assert term.casefold() in text.casefold(),(k,term)
 return text
firms={
 '70646':('HAPI SECURITIES LLC','311868','finhapi'),
 '23522':('APEX CLEARING CORPORATION','13071','finapex'),
 '69161':('DRIVEWEALTH LLC','165429','findw'),
 '23292':('FIDELITY BROKERAGE SERVICES LLC','7784','finfid'),
 '16514':('CHARLES SCHWAB & CO INC','5393','finsch'),
 '47257':('INTERACTIVE BROKERS LLC','36418','finib'),
 '21570':('VANGUARD MARKETING CORPORATION','7452','vgsec'),
 '26740':('NATIONAL FINANCIAL SERVICES LLC','13041','finnfs')}
assert b'https://services.sipc.org/api/MemberList' in raw('sipcdb')
members=json.loads(raw('sipcdata'))
for code,(name,crd,doc) in firms.items():
 matches=[m for m in members if m['reportingFileNumber']==code]
 assert len(matches)==1 and unescape(matches[0]['name'])==name,(code,matches)
 pdf=raw(doc)
 s=' '.join(subprocess.check_output(['pdftotext','-layout','-f','1','-l','5','-','-'],input=pdf).decode().split())
 assert 'SEC# 8-'+code in s and 'CRD# '+crd in s and name in re.sub('[.,]','',s),name
 if doc=='vgsec':assert 'VANGUARD BROKERAGE SERVICES' in s
 print(code,crd,name)
check('sipcinfo','The limit of SIPC protection is $500,000, which includes a $250,000 limit for cash.','A non-U.S. citizen with an account at a brokerage firm that is a member of SIPC is treated the same')
check('vgdisclosure','Vanguard Brokerage Services, a division of Vanguard Marketing Corporation, member FINRA and SIPC')
check('fprice','No minimums to invest','Fidelity mutual funds $0 for Fidelity funds','Brokerage services provided by Fidelity Brokerage Services LLC (FBS), and custodial and related services provided by National Financial Services LLC (NFS)')
check('ibprotect','Client securities accounts at Interactive Brokers LLC are protected by the Securities Investor Protection Corporation')
check('schcust','Charles Schwab & Co., Inc.','SIPC')
check('faccount','we do not open accounts for any new customers residing outside the United States','Customers residing outside the United States will not be allowed to purchase shares of mutual funds')
fidelity={'FSKAX':('315911693','.015%','Total Market Index Fund'),
          'FTIHX':('31635V638','.060%','Total Intl Index Fund'),
          'FXNAX':('316146356','.025%','US Bond Index Fund')}
tables=[t for t in tree('fzero').xpath('//table') if '$0K Minimum Investment' in norm(t)]
assert len(tables)==1
for ticker,(cusip,fee,title) in fidelity.items():
 rows=[r.xpath('./td|./th') for r in tables[0].xpath('.//tr') if ticker in norm(r)]
 assert len(rows)==1
 cells=rows[0]
 assert title in norm(cells[0]) and ticker in norm(cells[0]) and norm(cells[1])==fee
 assert cells[0].xpath('.//a/@href')==['https://fundresearch.fidelity.com/mutual-funds/summary/'+cusip]
 assert norm(tree(ticker.lower())).startswith(ticker+' - Fidelity')
 print(ticker,cusip,fee)
sch=check('schindex','index mutual funds with no minimum investment required','Non-U.S. residents are subject to country-specific restrictions')
for ticker,fee in [('SWTSX','0.030%'),('SWISX','0.060%'),('SWAGX','0.040%'),('SFENX','0.390%')]:
 if ticker!='SFENX':assert ticker in sch
 s=check(ticker.lower(),'Mutual Funds Symbol: '+ticker,fee,'Minimum Initial Investment No Minimum','Non-U.S. residents are subject to country-specific restrictions')
 if ticker=='SWISX':assert 'developed equity markets outside of the United States' in s
 print(ticker,fee)
if output:(output/'us.json').write_text(json.dumps(manifest,indent=2))
print('Checked',len(manifest),'public sources')

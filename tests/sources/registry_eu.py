"""Public sources. Use --replay PATH for local snapshots."""
from web_fetch import public_document
import json,re,sys,hashlib,subprocess
from pathlib import Path
urls={
 "lbanksw": "https://www.lb.lt/en/sfi-financial-market-participants/swedbank-ab",
 "lbankseb": "https://www.lb.lt/en/sfi-financial-market-participants/ab-seb-bankas",
 "lmem": "https://www.iidraudimas.lt/en/investment-insurance/list-of-members-0/",
 "lfaq": "https://www.iidraudimas.lt/en/investment-insurance/insurance-object-0/",
 "lchange": "https://www.iidraudimas.lt/en/following-the-merger-of-seb-banks-the-deposit-insurance-and-investor-protection-systems-will-change/",
 "ibmia": "https://registers.centralbank.ie/FirmRegisterDataPage.aspx?firmReferenceNumber=C423427&register=32",
 "icclistib": "https://www.investorcompensation.ie/participant/participant-firms.203.html?p=1&st=Interactive%20Brokers&sbe=&stype=",
 "iccelig": "https://www.investorcompensation.ie/claimant/eligibility.224.html",
 "icccomp": "https://www.investorcompensation.ie/claimant/scope-of-compensation-coverage.226.html",
 "ibie": "https://www.interactivebrokers.ie/en/general/security-investor-protection.php",
 "ibentity": "https://www.interactivebrokers.com/support/faq/content/ibkr-entity-carries-account-38458938",
 "ibroute": "https://www.interactivebrokers.com/en/choose-country-region.php",
 "ibdeny": "https://www.interactivebrokers.com/support/faq/content/am-russian-belarusian-national-resident-337465634",
 "ibaccept": "https://www.interactivebrokers.com/support/faq/content/accept-applicants-country-28216848",
 "tgeo": "https://helpcentre.trading212.com/hc/en-us/articles/12933782261917-What-are-the-supported-countries",
 "tprotect": "https://helpcentre.trading212.com/hc/en-us/articles/360007315158-How-is-my-money-protected",
 "tid": "https://helpcentre.trading212.com/hc/en-us/articles/19180493657245-How-do-I-verify-my-identity",
 "taddr": "https://helpcentre.trading212.com/hc/en-us/articles/4404372465809-How-do-I-verify-my-address",
 "cfirm": "https://www.cysec.gov.cy/en-GB/entities/investment-firms/cypriot/89835/",
 "cinfo": "https://www.cysec.gov.cy/en-GB/investor-protection/tae/information/",
 "bafin": "https://portal.mvp.bafin.de/database/InstInfo/institutDetails.do?cmd=loadInstitutAction&institutId=109603",
 "edwpdf": "https://www.e-d-w.de/Dokumente/sonstige-Dokumente/Institutsliste-Stand-14-Dezember-2026.pdf",
 "edwlist": "https://www.e-d-w.de/Anleger/",
 "dfsa": "https://www.dfsa.ae/public-register/firms/interactive-brokers-uk-limited-difc-branch",
 "ibdubinfo": "https://www.interactivebrokers.co.uk/en/general/about/difc-branch-information.php",
 "ibukguide": "https://www.interactivebrokers.co.uk/en/accounts/forms-and-disclosures-services-guide.php",
 "ibuk": "https://www.interactivebrokers.co.uk/en/general/security-investor-protection.php",
 "sipc": "https://www.sipc.org/for-investors/what-sipc-protects"
}
import os
output=Path(os.environ["QA_OUT"]) if os.environ.get("QA_OUT") else None
from lxml import html
from concurrent.futures import ThreadPoolExecutor
P=Path(sys.argv[2]) if '--replay' in sys.argv else Path(__file__).parent
checks={
'lbanksw':['"Swedbank", AB','Authorization code: LB000298','Company code: 112029651'],
'lbankseb':['AB SEB bankas','Authorization code: LB000258','Company code: 112021238'],
'lmem':['Swedbank','AB SEB bankas','Fund of Liabilities to Investors','22,000 euros per investor'],
'lfaq':['payout cannot exceed the sum of 22 000 euro','not able to return to the investor'],
'lchange':['January 1, 2027','Tagatisfond','supplementary','up to 2,000 euros per investor','up to 22,000 euros per investor'],
'ibmia':['Interactive Brokers Ireland Limited','Reference No: C423427','Client Money Rules : Yes','Executing client orders','Units in collective investment undertakings','Safekeeping and administration'],
'icclistib':['423427 Interactive Brokers Ireland Limited MiFID Investment Firm FUNDA'],
'iccelig':['An eligible investor is a private customer of a failed investment firm','professional or institutional investors','units in collective investment schemes'],
'icccomp':['90% of the amount lost','maximum of €20,000'],
'ibie':['Irish Investor Compensation Scheme','90% of the amount lost','€20,000','not against loss of market value'],
'ibentity':['top of their Activity Statement','country of legal residency','Choose Your Country or Region'],
'ibroute':['United Arab Emirates','Lithuania','Poland','Cyprus'],
'ibdeny':['Updated as of February 02, 2024','all citizens of these countries who do not live in the EU','opening new positions or increasing existing positions','in European exchanges','denominated in an EU currency','custodied at an EU Central Securities Depository'],
'ibaccept':['We cannot accept applications','sanctions lists','higher risk'],
'tgeo':['country of residence','newly created account','Trading 212 Markets Ltd.','Trading 212 EU GmbH'],
'tprotect':['Trading 212 Markets Ltd. Protection','Investors Compensation Fund (ICF) for up to €20,000','German Investor Compensation Scheme (EdW) up to €20,000'],
'tid':['Trading 212 Markets Ltd.','Russian or Belarusian national, we will require a CH/EEA residence permit'],
'taddr':['Trading 212 Markets Ltd. must be no older than six months','For Russian/Belarusian nationals','EU/EEA/Switzerland','substantial proof of consumption'],
'cfirm':['Trading 212 Markets Ltd','Licence Number: 398/21','Company Registration Number: 409763','Lithuania','Poland'],
'cinfo':['non-professional investor-clients','lower of 90% of the cumulative covered claims','€20.000'],
'bafin':['Trading 212 EU GmbH','Bafin-ID: 10109603','Gattung: Wertpapierinstitut'],
'edwpdf':['Trading 212 EU GmbH Ratingen'],
'edwlist':['90% der Forderung','20.000 EUR pro Anleger','Währung eines EU-Mitgliedstaates oder auf Euro'],
'dfsa':['Interactive Brokers (U.K.) Limited (DIFC Branch)','DFSA Reference Number: F008423','Retail Clients','Arranging Custody','Arranging Deals in Investments','Units'],
'ibdubinfo':['DFSA licence number F008423','CL8717','delivered by or through Interactive Brokers in the UK','might not be available'],
'ibukguide':['Principal Trading Account','IBLLC is the carrying broker','three-way agreement with IBUK and IBLLC','Covered Products Account','IBUK is the carrying broker'],
'ibuk':['To the extent that your securities and cash are custodied at IBLLC','$500,000','cash sublimit of $250,000'],
'sipc':['$500,000','$250,000','A non-U.S. citizen','treated the same as a resident or citizen of the United States']}
def read(k):
 url=urls[k]
 raw=public_document(['curl','-fsSL','--proto','=https','--proto-redir','=https','--retry','2','--max-time','35','--max-filesize','2500000',url]) if '--replay' not in sys.argv else (P/(k+'.raw')).read_bytes()
 if raw[:4]==b'%PDF':s=subprocess.check_output(['pdftotext','-layout','-','-'],input=raw).decode();h=None
 else:
  h=html.fromstring(raw,parser=html.HTMLParser(encoding='UTF-8'))
  for n in h.xpath('//script|//style|//svg|//noscript'):n.drop_tree()
  s=h.text_content()
 s=' '.join(s.split())
 assert all(v in s for v in checks[k]),(k,[v for v in checks[k] if v not in s])
 return k,(h,s,dict(url=url,sha256=hashlib.sha256(raw).hexdigest()))
with ThreadPoolExecutor(5) as pool:db=dict(pool.map(read,checks))
names=dict(zip('AT BE BG HR CY CZ DK EE FI FR DE GR HU IS IE IT LV LI LT LU MT NL NO PL PT RO SK SI ES SE CH AE RU BY GB'.split(),'Austria,Belgium,Bulgaria,Croatia,Cyprus,Czech Republic,Denmark,Estonia,Finland,France,Germany,Greece,Hungary,Iceland,Ireland,Italy,Latvia,Liechtenstein,Lithuania,Luxembourg,Malta,Netherlands,Norway,Poland,Portugal,Romania,Slovakia,Slovenia,Spain,Sweden,Switzerland,United Arab Emirates,Russian Federation,Belarus,United Kingdom'.split(',')))
eea=list(names)[:30];eu=[k for k in eea if k not in ('IS','LI','NO')]
assert len(eu)==27
assert all(names[k]+' Freedom Of Service' in db['ibmia'][1] for k in eea if k!='IE')
site={a.text_content().strip():a.get('href') for a in db['ibroute'][0].xpath('//a[@href]')}
assert set(n for n,v in site.items() if v=='https://www.interactivebrokers.ie')=={names[k] for k in eea}
cols={}
for t in db['tgeo'][0].xpath('//table'):
 head=t.xpath('preceding::*[self::h2 or self::p or self::strong or self::button][1]')[0].text_content().strip()
 for e in t.xpath('.//td'):cols[e.text_content().strip()]=head
out={}
for c,n in names.items():
 b=cols.get({'CY':'Republic of Cyprus','FR':'France & Overseas*'}.get(c,n))
 target='Trading 212 Markets Ltd.' if c in 'BG LT HR MT CZ PL EE CY GR RO HU SK IT SI LV'.split() else 'Trading 212 EU GmbH' if c in 'DE LU AT NL DK NO FI PT FR ES IS SE IE CH LI'.split() else 'Trading 212 UK Ltd.' if c in ['AE','GB'] else None
 assert target==b,(c,b,target)
 out[c]={'newTrading212':b,'ibkrWebsite':site.get(n),'ibieMiFID':'home' if c=='IE' else 'freedom_of_service' if c in eea else None}
assert db['tid'][1].index('Trading 212 Markets Ltd.')<db['tid'][1].index('CH/EEA residence permit')<db['tid'][1].index('Trading 212 EU International passport')
x={'date':'2026-12-22','sources':{k:v[2] for k,v in db.items()},'residences':out,
   'scope':'IBKR website routing and MiFID passports do not confirm account assignment. Verify client agreement and Activity Statement. Trading 212 applies to new accounts. Citizenship restrictions apply separately.',
   'limits':{'IBIE':{'scheme':'Irish ICS / ICCL','ref':'C423427','sources':['ibmia','icclistib','iccelig','icccomp','ibie']},'T212CY':{'scheme':'ICF','ref':'398/21','sources':['cfirm','tprotect','cinfo']},'T212DE':{'scheme':'EdW','ref':'10109603','sources':['bafin','tprotect','edwlist','edwpdf'],'cash':'EUR and EU member state currencies only'}},
   'restrictions':{k:checks[k] for k in ['tid','taddr','ibdeny','ibaccept','dfsa','ibdubinfo','ibukguide','ibuk','sipc']}}
for i in x['limits'].values():i.update(maxEUR=20000,coveredFraction=0.90)
x['limits']['SwedbankLT']={'ref':'LB000298','maxEUR':22000,'sources':['lbanksw','lmem','lfaq']}
x['limits']['SEBLT']={'ref':'LB000258','maxEUR':22000,'sources':['lbankseb','lmem','lfaq','lchange'],'planned':'2027-01-01. Verify completion before switching to EE Tagatisfond EUR 20,000 + Lithuanian supplement EUR 2,000. Eligibility under Estonian scheme required.'}
if output:(output/'eu.json').write_text(json.dumps(x,ensure_ascii=False,indent=1))
print('Passed',len(db),'sources,',len(eu),'EU countries,',len(eea),'EEA countries,',len(out),'residences')

"""Public sources. Use --replay PATH for local snapshots."""
from web_fetch import public_document
import re, json, hashlib, subprocess, sys
from pathlib import Path
urls={
 "iiddep": "https://www.iidraudimas.lt/en/deposit-insurance-0/list-of-members/",
 "iidbro": "https://www.iidraudimas.lt/en/investment-insurance/list-of-members-0/",
 "iidlimit": "https://www.iidraudimas.lt/en/investment-insurance/insurance-object-0/",
 "iidscope": "https://www.iidraudimas.lt/en/deposit-insurance-0/deposit-insurance/",
 "lbseb": "https://www.lb.lt/en/sfi-financial-market-participants/ab-seb-bankas",
 "lbsw": "https://www.lb.lt/en/sfi-financial-market-participants/swedbank-ab",
 "iidseb": "https://www.iidraudimas.lt/en/following-the-merger-of-seb-banks-the-deposit-insurance-and-investor-protection-systems-will-change/",
 "sebmerge": "https://www.seb.lt/en/bank-merger",
 "swdep": "https://www.swedbank.lt/private/home/more/depositInsurance?language=ENG",
 "sw": "https://www.swedbank.lt/private/investor/funds/allFunds?language=ENG",
 "sebfund": "https://www.seb.lt/en/private/savings-and-investments/investments/investment-funds",
 "seborder": "https://www.seb.lt/en/private/savings-and-investments/investments/terms-processing-orders-subscription-conversion-or",
 "seblist": "https://e.seb.lt/web/ipank.p?act=VPFOND&lang=ENG",
 "sebfees": "https://www.seb.lt/en/private/savings-and-investments/investments/fees-investment-funds",
 "sebgkid": "https://seb.se/pow/fmk/KIID/LU/EN/LU2625197087_en.pdf",
 "sebskid": "https://seb.se/pow/fmk/KIID/LU/EN/LU2625068783_en.pdf",
 "sebp3": "https://seb.se/pow/fmk/2500/fp_eng/FP_SEB_Fund_3.pdf",
 "sebp5": "https://seb.se/pow/fmk/2500/fp_eng/FP_SEB_Fund_5.pdf",
 "sebagreement": "https://www.seb.lt/sites/default/files/tac/vp_saskaitos_tvarkymo_sutartis_en_20260702.pdf",
 "ingdoc": "https://www.ing.de/dokumente/einlagensicherung/",
 "ing": "https://www.ing.de/ueber-uns/unternehmen/einlagensicherung/",
 "edben": "https://edb-banken.de/en/what-we-do",
 "swgl": "https://www.swedbank.lt/private/investor/funds/allFunds/list/details?tunnusnr=SWRAGLC&language=ENG",
 "swem": "https://www.swedbank.lt/private/investor/funds/allFunds/list/details?tunnusnr=SWERAEEC&language=ENG",
 "swb": "https://www.swedbank.lt/private/investor/funds/allFunds/list/details?tunnusnr=SWRCBEUC&language=ENG",
 "swbn": "https://www.swedbank.lt/private/investor/funds/allFunds/list/details?tunnusnr=SWEDCB1&language=ENG",
 "sebg": "https://e.seb.lt/web/ipank.p?act=VPFONDINFO&isin=LU2625197087&lang=ENG",
 "sebs": "https://e.seb.lt/web/ipank.p?act=VPFONDINFO&isin=LU2625068783&lang=ENG"
}
import os
output=Path(os.environ["QA_OUT"]) if os.environ.get("QA_OUT") else None
from lxml import html
from concurrent.futures import ThreadPoolExecutor
P=Path(sys.argv[2]) if '--replay' in sys.argv else Path(__file__).parent
records={
'iiddep':['Commercial Banks:', 'Swedbank','SEB bankas'],
'iidbro':['Commercial banks:', 'Swedbank','SEB bankas'],
'iidlimit':['22 000 euro','Investment risk is not object'],
'iidscope':['EUR 100,000'],
'lbseb':['AB SEB bankas','112021238'],
'lbsw':['Swedbank','112029651'],
'iidseb':['January 1, 2027','SEB Bank AS','Tagatisfond','20,000 euros','2,000 euros','only to investors covered'],
'sebmerge':['1 January 2027','Estonian Commercial Register','SEB Bank AS','Tagatisfond'],
'swdep':['EUR 100 000','EUR 22, 000','incapable of returning'],
'sw':['You can invest as little as EUR 1','Access Edge Global','Access Edge Emerging Markets','Corporate Bond Europe','Corporate Bond Nordic'],
'sebfund':['minimum amount of an investment is 1 euro','Buy funds'],
'seborder':['SEB Global All Countries Exposure Fund','SEB Euro Short Rate Fund'],
'seblist':['SEB Euro Short Rate Fund','SEB Global All Countries Exposure Fund'],
'sebfees':['SEB Euro Short Rate Fund 0.01%','Fee is calculated every month'],
'sebgkid':['LU2625197087','special agreement','5 year(s)','Intended retail investor'],
'sebskid':['LU2625068783','special agreement','1 year(s)','Intended retail investor'],
'sebp3':['available to all kinds of investors at the discretion','charging the latter advisory','LU2625197087'],
'sebp5':['All eligible investors','fee-based portfolio','6 to 18 months'],
'sebagreement':['General Terms of Trading in the Fund Units','separate written agreement on units of a specific Fund','in the online banking system'],
'ingdoc':['ING-DiBa AG','100.000 Euro'],
'ing':['100.000 Euro','Entschädigungseinrichtung deutscher Banken (EdB)'],
'edben':['90% of liabilities up to a limit of 20,000 euros per investor','100,000 euros per person and bank']}
sw=[('swgl','Access Edge Global','SE0015192349','MSCI World Net',5),('swem','Access Edge Emerging Markets','SE0013876950','MSCI Emerging Markets Net',5),('swb','Corporate Bond Europe','SE0015948617','Iboxx Euro Corporate Overall Total Return',3),('swbn','Corporate Bond Nordic','SE0017072416','Solactive SEK FRN IG Credit MVAL EUR Hedged Index',3)]
seb=[('sebg','Global All Countries Exposure Fund','LU2625197087','MSCI AC World Net Return Index',5),('sebs','Euro Short Rate Fund','LU2625068783','6 to 18 months',1)]
funds=[]
for k,n,i,b,y in sw+seb:
 is_sw=k.startswith('sw')
 name='Swedbank Robur '+n if is_sw else 'SEB '+n+' (UC)'
 records[k]=[b,'One time investment','Regular investment',f'({y}+ years)',name+' '+i+' EUR'] if is_sw else [b,n,'ISIN code '+i+' Class UC (EUR)','Dividends are reinvested']
 funds.append(dict(name=name,isin=i,currency='EUR',minYears=y,source=k,brokerMinEUR=1,minSource='sw' if is_sw else 'sebfund',specialAgreement=not is_sw))
def verify(k):
 url=urls[k]
 raw=public_document(['curl','-fsSL','--max-time','32','--retry','2','--proto','=https','--proto-redir','=https',url]) if '--replay' not in sys.argv else (P/(k+'.web')).read_bytes()
 if raw.startswith(b'%PDF'):s=subprocess.check_output(['pdftotext','-layout','-','-'],input=raw).decode()
 else:
  h=html.fromstring(raw,parser=html.HTMLParser(encoding='UTF-8'))
  for node in h.xpath('//script|//style|//svg'):node.drop_tree()
  s=' '.join(h.itertext())
  if k=='seblist':
   for _,n,i,_,_ in seb:
    row=h.xpath('//tr[td/a[contains(@onclick,"act=VPFONDINFO") and contains(@onclick,"isin='+i+'")]]')
    assert len(row)==1 and all(t in ' '.join(row[0].itertext()) for t in (n,'EUR','Buy','Sell')),(k,i)
 s=' '.join(s.split())
 missing=[t for t in records[k] if t not in s]
 assert not missing,(k,missing)
 return k,dict(url=url,sha256=hashlib.sha256(raw).hexdigest())
with ThreadPoolExecutor(5) as pool:sources=dict(pool.map(verify,records))
result=dict(asof='2026-12-22',coverage={'LT':dict(entities={'SWED':'Swedbank, AB (112029651)','SEB':'AB SEB bankas (112021238)'},depositEUR=100000,investorEUR=22000,scheme='IID',SEBplanned='2027-01-01 if registered, SEB Bank AS Lithuanian branch, Tagatisfond 100000 deposits and 20000 investments, plus Lithuanian 2000 top-up only if eligible in Estonia'), 'DE':dict(ING='ING-DiBa AG',scheme='EdB',depositEUR=100000,investorPct=90,investorEUR=20000)},funds=funds,sources=sources)
if output:(output/'lt.json').write_text(json.dumps(result,ensure_ascii=False,indent=1))
print('OK',len(sources),'sources',len(funds),'funds')

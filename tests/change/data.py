"""Independent invariants for the public inputs. No generated reports or private downloads."""
from pathlib import Path
import json
import os
import subprocess
import sys
import re
from urllib.parse import urlparse

DATA = Path(__file__).resolve().parents[2] / 'data'
sys.path.insert(0, str(DATA.parent / 'scripts'))
from research import distinct, rows

# R141. A brief upstream 503 during live evidence collection is not a
# permanent refusal. A bad URL, persistent outage or failed check must fail.
sys.path.insert(0,str(DATA.parent/'tests/sources'))
from web_fetch import public_document, parse_public_json
def test_evidence_fetch():
    for codes in ([503,502,504,200], [404], [403], [503]*6):
        remaining=iter(codes)
        waits=[]
        def sample(command, **opts):
            status=next(remaining)
            if status==200:return b'actual response'
            raise subprocess.CalledProcessError(22, command, stderr=f'curl: (22) The requested URL returned error: {status}\n'.encode())
        try:
            assert public_document(['curl','-fsSL','https://example.org'],sample,waits.append)==b'actual response'
            assert codes[-1]==200
        except subprocess.CalledProcessError:
            assert codes[-1]!=200
        assert not list(remaining) and len(waits)==len(codes)-1
test_evidence_fetch()

# R142. A 200 response may lack a document. Only retry a decoding failure.
def test_monthly_observation():
    def unexpected():
        raise AssertionError('Do not replace a readable response')
    sample=b'{"periods":[]}'
    assert parse_public_json(sample,unexpected)=={'periods':[]}
    assert parse_public_json(b'',lambda:sample)=={'periods':[]}
    try:
        parse_public_json(b'<html>',lambda:b'')
    except json.JSONDecodeError:
        pass
    else:
        raise AssertionError('Missing source silently accepted')
test_monthly_observation()


# R147. A maib HTTP 200 sometimes contains just a script and an empty body.
# Only a fresh successful rendering of the exact document may supply visible text.
def test_current_account_page():
    from web_fetch import render_empty_page
    from playwright.sync_api import TimeoutError as BrowserTimeout
    url='https://www.maib.md/en/persoane-fizice/conturi-curente'
    shell=b'<html><head><script src="/loader"></script></head><body></body></html>'
    calls=[]
    def render(address):
        calls.append(address)
        return address,200,' Current accounts\n  New terms '
    assert render_empty_page(url,shell,render)=='Current accounts New terms'
    for raw in (b'<body>New terms<script src="/x"></script></body>',
                b'<html><body></body></html>', b'<body>Refused</body>'):
        assert render_empty_page(url,raw,render) is None
    assert calls==[url]
    def delayed(address):
        calls.append(address)
        if len(calls)<3:
            raise BrowserTimeout('temporary')
        return address,200,'Fresh response'
    assert render_empty_page(url,shell,delayed,pause=lambda _:None)=='Fresh response'
    assert calls==[url]*3
    calls.clear()
    def outage(address):
        calls.append(address)
        raise BrowserTimeout('missing main')
    try:
        render_empty_page(url,shell,outage,pause=lambda _:None)
    except BrowserTimeout:
        assert calls==[url]*3
    else:
        raise AssertionError('Persistent timeout accepted')
    for response in [(url+'/other',200,'current accounts'),('https://example.org/',200,'current accounts'),
                     (url,403,'current accounts'),(url,200,'   ')]:
        try:
            render_empty_page(url,shell,lambda _:response)
        except ValueError:
            continue
        raise AssertionError('Accepted unrelated, empty or unsuccessful evidence')
test_current_account_page()


# R148. The original HTML path must not count a withdrawn, explicitly hidden condition either.
def test_static_account_terms():
    from lxml import html
    from web_fetch import static_account_terms
    for attr in ('hidden','style="display:none"','style="color:black; DISPLAY : none !important;"',
                 'style="visibility:hidden"'):
        page=html.fromstring(f'<main>New terms<span {attr}>Old offer</span> apply</main>')
        assert static_account_terms(page)=='New terms apply'
    assert static_account_terms(html.fromstring('<main>Current <span>terms</span></main>'))=='Current terms'
test_static_account_terms()


def read(name):
    if name.startswith('research/'):
        return list(rows(name.split('/')[1]))
    return json.loads((DATA / (name + '.json')).read_text(encoding='utf-8'), object_pairs_hook=distinct)


def unique(rows, key):
    keys = [row[key] for row in rows]
    assert len(set(keys)) == len(keys), key
    return set(keys)


def check_rebuild_inputs():
    root = DATA.parent
    docs = [root / 'README.md', root / 'AGENTS.md']
    for folder in ('requirements', 'tests', 'data'):
        docs.extend((root / folder).rglob('*.md'))
    for doc in docs:
        for link in re.findall(r'\]\(([^)#]+)', doc.read_text()):
            if not urlparse(link).scheme:
                target = (doc.parent / link).resolve()
                assert target.is_relative_to(root) and target.exists(), (doc, link)
    schedule = (root / 'tests/README.md').read_text() + (root / 'README.md').read_text()
    tasks = set(json.loads((root / 'package.json').read_text())['scripts'])
    documented = {task or shortcut for task, shortcut in
                  re.findall(r'npm (?:run ([a-z0-9:-]+)|(test|start)\b)', schedule)}
    assert tasks == documented, tasks ^ documented
    # Both public addresses must point search engines at the same primary host.
    primary = 'https://ra.iroslyakov.com/'
    for page, suffix in [('index.html', ''), ('brochure.html', 'brochure')]:
        html = (root / 'dist' / page).read_text()
        assert re.findall(r'<link rel="canonical" href="([^"]+)">', html) == [primary + suffix], page
    inputs = {str(p.relative_to(DATA)) for p in DATA.glob('*/*')
              if p.is_file() and p.parent.name not in ('research', 'rial')}
    inputs.add('rial/brochure.html')
    markers = set()
    for template in (root / 'src').glob('*/*.in'):
        markers.update(re.findall(r'\{\{([\w./-]+)\}\}', template.read_text()))
    assert inputs == markers - {'scripts', 'origin'}, inputs ^ (markers - {'scripts', 'origin'})
    for folder in (DATA, root / 'tests/fixtures', root / 'src/templates'):
        for path in folder.rglob('*.json'):
            json.loads(path.read_text(), object_pairs_hook=distinct)
    print(f'Build inputs {len(inputs)}, documented tasks {len(tasks)}, Markdown files {len(docs)}')


check_rebuild_inputs()
from maintenance import inspect
inventory = inspect()
if os.environ.get('QA_OUT'):
    (Path(os.environ['QA_OUT']) / 'inventory.json').write_text(json.dumps(inventory, indent=2))
for section in ['comments', 'course', 'slide-links']:
    for url in unique(read('rial/' + section), 'url'):
        target = urlparse(url)
        assert target.scheme in ('http', 'https') and target.hostname and not target.username, url

examples = read('rial/model-portfolios')
assert unique(examples, 'slide') == {836, 838, 840, 843, 846}
for example in examples:
    assert abs(sum(example['percentByISIN'].values()) - 100) < 1e-8

manifest = read('research/sources')
sources = unique(manifest, 'source')
assert len(unique(manifest, 'url')) == 378
for row in manifest:
    assert row['url'].startswith('https://') and re.fullmatch('[a-f0-9]{64}', row['sha256'])
for path in sorted((DATA / 'research').glob('*.json')):
    for row in read('research/' + path.stem):
        for key in ('source', 'source2'):
            if row.get(key):
                assert row[key] in sources, (path.stem, row[key])

# R137. The IBKR directory can return typed rows and temporary unknowns
# in one response. Retain the successful records and require the exact conid.
sys.path.insert(0,str(DATA.parent/'tests/sources'))
import product_checks
def contract_failover():
    vt={'conid':52197301,'type':'ETF','ticker':'VT','currency':'USD','listingExchange':'ARCA','allExchanges':'ARCA,IEX'}
    other={**vt,'conid':150029461,'ticker':'CHSPI','currency':'CHF','listingExchange':'EBS','allExchanges':'EBS'}
    unknown={'conid':52197301,'assetClass':'unknown','ticker':'IBCID52197301','error':'no contract found'}
    first=[other,unknown]
    calls=[]
    def lookup(ids):
        calls.append(ids)
        return [vt]
    assert product_checks.complete_contracts(first,lookup)==[other,vt]
    assert product_checks.complete_contracts([other,vt],lookup)==[other,vt]
    assert calls==[[52197301]]
    for bad in ([],[other],[vt,vt],[unknown],[{'conid':52197301,'ticker':'VT'}]):
        try:product_checks.complete_contracts(first,lambda ids:bad)
        except (ValueError,AssertionError):pass
        else:raise AssertionError(bad)
    wrong={**vt,'type':'STK'}
    assert product_checks.complete_contracts([wrong],lookup)==[wrong]
    assert calls==[[52197301]]
contract_failover()

# R118. Country directories for research candidates must never grant a trade.
candidates=read('research/international-candidates')
assert unique(candidates,'crd')=={16843,277027,104982,288202}
used_codes={firm['code'] for firm in read('accounts/directory')['entities'].values()}
geography=read('geography/countries')
for row in candidates:
    assert not row['enabled'] and 'SEC '+row['sec'] not in used_codes
    assert row['reason'] and set(row['references'].values())<=sources
    assert {'broker','territory','product'}<=row['references'].keys()
    territories=row['addressList']
    assert territories==sorted(set(territories))
    # Tradier also lists the US Minor Outlying Islands. The form does not.
    hidden={x for x in territories if not geography[x].get('selectable')}
    assert hidden==({'UM'} if row['crd']==104982 else set())
    assert len(territories)=={16843:27,277027:56,104982:164,288202:0}[row['crd']]
    if row['crd']==288202:
        assert row['passports']==['KZ'] and row['identified']==['BND','VTI']
    else:
        assert not row['identified'] and row['clearingCRD']==13071
# R124. Membership does not follow a person's citizenship or spending currency.
assert {c for c,row in geography.items() if row.get('offshoreControl')=='BCEAO'}==set(
    json.loads((DATA.parent/'tests/fixtures/access-world.json').read_text())['waemu'])
assert {c for c,row in geography.items() if row.get('offshoreControl')=='NBU'}=={'UA'}
# R110. The institution list and account terms have different roles.
reserve=read('research/reserve-registers')
# R134. For two bank options in one country (LT, DE), verify both.
assert len(reserve)==len({(r['residence'],r['name'])for r in reserve})
# R136. Adding another active bank without an independent reference is a regression.
ir=read('accounts/ir')['banks']
expected_banks=set(ir)-{'RU','BY'}
assert len(expected_banks)==27 and {'PL','CH'}<=expected_banks
assert {r['residence']for r in reserve}==expected_banks
assert {(r['residence'],r['name'])for r in reserve}=={(c,x[0])for c in expected_banks for x in ir[c]}
proofs={row['source']:row['url'] for row in manifest}
source_map=read('sources/index')['registers']
for row in reserve:
    lines=read('accounts/ir')['banks'][row['residence']]
    name,product,proof,*limit=next(v for v in lines if v[0]==row['name'])
    c=row['residence']
    # R135. The balance in KHR differs from the one in USD for the same account.
    floors={'UZ':{'UZS':1000},'OM':{'OMR':100},'KW':{'KWD':500},'KH':{'KHR':4000,'USD':1}}
    assert limit==([floors[c]] if c in floors else []),c
    assert source_map[proof.removeprefix('$registers.')]==proofs[row['source']]
    assert product!=proof and row['legalName'] and row['registry']
pairs = read('research/pairs')
assert len(pairs) == len({(x['country'], x['citizenship']) for x in pairs}) == 64
assert {x['citizenship'] for x in pairs} == {'BY', 'RU'}
assert {x['country'] for x in pairs} == unique(read('research/tax'), 'country')
assert sum(x['public_cases'] for x in pairs) == 4
assert all(0 <= x['opened_reports'] <= x['public_cases'] for x in pairs)
prices = read('research/housing-official')
assert len(prices) == len({(x['source'], x['metric'], x['period'], x['location']) for x in prices}) == 365
assert all(x['price'] > 0 for x in prices)
assert sum(x['rows'] for x in read('research/housing-coverage')) == 1540
funds = read('funds/listings')
listings = funds['listings']
matches = read('research/matches')
assert len(matches) == len({(x['source'], x['product_id'], x['site_id']) for x in matches}) == 179
assert len({(x['source'], x['product_id']) for x in matches}) == 124
# R149. Bolero names the broker symbol next to the ISIN, without a trading venue or currency.
# An ISIN can match multiple site listings. Do not copy their tickers into the broker column.
bolero = [row for row in matches if row['source'] == 'bolcat']
assert len({r['isin'] for r in bolero}) == 8
assert all(r['broker_symbol'] and r['match']=='playlist' and not r['broker_ccy']
           and not r['broker_venue'] for r in bolero)
assert {r['broker_symbol'] for r in bolero if r['isin']=='IE00BK5BQT80'} == {'VWCE'}
assert {(r['symbol'],r['broker_symbol']) for r in bolero if r['isin']=='IE00B3YLTY66'} == {('SPYI','IMIE')}
for row in matches:
    listing = listings[row['site_id']]
    for key, field in [('isin', 'isin'), ('symbol', 'ticker'), ('exchange', 'venue'), ('ccy', 'ccy')]:
        assert row[key] == listing[field], (row['site_id'], key)
# Historical matches cannot by themselves enable a new venue.
from catalogue import catalogue
from collections import Counter
import csv
public=catalogue()['funds/listings.json']['listings']
def decision(r):
    key=r['site_id']
    if r['match']=='quote':
        assert public[key]['quote'] and public[key]['ticker']==r['broker_symbol']
        return 'Fidelity'
    if r['match']=='exact_listing':
        if r['dealer_exclusions']:
            assert key=='SGOV' and not public[key].get('proof')
            return 'restricted'
        if key=='CHSPI':
            assert key not in public
            return 'archive'
        assert public[key]['proof']
        return 'Trading 212'
    if r['source']=='ingcat' and key in ('VWCE','IS3N'):return 'ING Xetra (separate proof)'
    if r['source']=='hlvwrp' and key=='VWRP':return 'HL LSE (separate proof)'
    return 'research only'
decisions=[decision(r) for r in matches]
assert Counter(decisions)=={'Fidelity':7,'Trading 212':22,'restricted':1,'archive':1,
    'ING Xetra (separate proof)':2,'HL LSE (separate proof)':1,'research only':145}
if os.environ.get('QA_OUT'):
    with (Path(os.environ['QA_OUT'])/'match-review.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.writer(stream,delimiter=';')
        keys=['broker','site_id','isin','symbol','exchange','ccy','match','broker_symbol','broker_venue']
        writer.writerow(keys+['decision'])
        for r,result in zip(matches,decisions):writer.writerow([r[k] for k in keys]+[result])
archive=json.loads((DATA/'research/archive.json').read_text())
evidence=json.loads((DATA/'research/review-2026-12.json').read_text())
assert {r['broker'] for r in archive if 'broker' in r}==set(evidence['archived'])
assert all(r['reason'] for r in archive)
assert all(row['sources'] for row in evidence['archived'].values())
# R79. Never drop a listing from the tax snapshot, or count hedged classes as separate portfolios.
tax = read('research/fund-tax')
assert unique(tax, 'site_id') == set(listings)
classes = read('research/fund-classes')
assert unique(classes, 'isin') == {row[1] for row in read('markets/lightyear').values()}
for row in classes:
    assert 0 < row['ter_pct'] < 1 and 1 <= row['priips'] <= 7
    assert row['distribution'] in ('Accumulating', 'Distributing')
portfolios = read('research/portfolios')
assert unique(portfolios, 'portfolio') == {x['portfolio'] for x in tax if x['portfolio']}
assert len(portfolios) == 63 and all(x['portfolio'] for x in tax)
for k in ['ETFBCASH','ETFBTBSP','XACTOBLIG','FLIN','INDA']:
    latest, = [r for r in portfolios if r['portfolio']==k]
    assert latest['product_ref'] in read('sources/index')['instruments'] and latest['sum_pct'] is None
    status, = [r for r in tax if r['site_id']==k]
    assert status['hmrc_history']==status['dk_2026']==0
for row in tax:
    assert funds['classes'][listings[row['site_id']]['isin']]['fund'] == row['portfolio']
for row in portfolios:
    assert set(row['site_ids'].split(', ')) == {t['site_id'] for t in tax if t['portfolio'] == row['portfolio']}
for key, n, subtotal in [('IBTC', 90, 12034459), ('VAGF', 12395, 6133882887), ('CHSPI', 200, 5230208921), ('IGLS', 19, 2930758000),
                         ('SPOL', 16, 481298000), ('IMIB', 40, 129746000)]:
    row, = [r for r in portfolios if r['portfolio'] == key]
    assert (row['rows'], row['reported_subtotal'], row['difference']) == (n, subtotal, 0)
    assert round(subtotal * 100 / row['nav'], 6) == row['sum_pct']
for t in tax:
    if t['site_id'] in ('VAGS', 'VAGU', 'VAGF', 'VAGX'):
        assert (t['portfolio'], t['hmrc_history'], t['dk_2026']) == ('VAGF', 1, 0)
# R112. A breakdown by top issuers, sectors or holdings is not a full inventory.
snapshots={row['portfolio']:row for row in portfolios}
for key,n in {'VAB':1353,'VSC':482,'IS0L':66,'IS0M':95,'IS0P':52,'IFRB':52,
              'EUNH':552,'IGLT':70,'CBU7':87,'IAEX':29,'SXR2':82,'SAUS':41}.items():
    row=snapshots[key]
    assert row['as_of']=='2026-11-30' and row['securities']==n
    field='sectors' if key in ('VAB','VSC') else ('top10' if key in ('IAEX','SXR2','SAUS') else 'issuers')
    shown=row[field]
    assert row['rows']==len(shown)==len({name for name,weight in shown})<n
    assert abs(sum(weight for name,weight in shown)-row['sum_pct'])<0.06
    assert row['source'] in sources and row['source'].startswith('facts')
    assert all(weight>0 or name=='Cash' for name,weight in shown)
    record,=[x for x in tax if x['site_id']==key]
    assert (record['hmrc_history'],record['dk_2026'])==(int(field!='sectors'),int(field=='top10'))
# R113. Fund weights, not benchmark constituents. Coupon rates are part
# of the bond description and must not be read as portfolio weights.
for key,n,total,day in [('CS1',35,77.84,'23'),('GRE',27,82.34,'23'),('X03G',67,21.54,'29'),('XB4A',20,86.82,'29')]:
    row=snapshots[key]
    assert (row['securities'],row['sum_pct'],row['as_of'])==(n,total,'2026-10-'+day)
    assert row['rows']==len(row['top10'])==len({name for name,w in row['top10']})==10
    assert abs(sum(w for name,w in row['top10'])-total)<0.06
    assert listings[key]['isin'] in proofs[row['source']]
    record,=[x for x in tax if x['site_id']==key]
    assert (record['hmrc_history'],record['dk_2026'])==(1,int(key=='GRE'))
assert snapshots['X03G']['top10'][0]==['Germany, Bund 2.9% 15feb2036, EUR',2.63]
# R82. Securities identifiers are not proof of holdings or tradability.
records = read('research/fund-registration')
assert unique(records, 'site_id') == {'SBMX', 'SBRB', 'SBGB'}
assert unique(records, 'registration') == {'3555', '3785', '3629'}
assert all(listings[z['site_id']]['isin'] == z['isin'] for z in records)
for row in tax:
    assert funds['classes'][listings[row['site_id']]['isin']]['fund'] == row['portfolio']
for row in portfolios:
    if row['portfolio'] in ('XSMI', 'CAC', 'FWRA', 'SBMX', 'SBRB', 'SBGB'):
        assert len(row['top10']) == row['rows'] == 10
        assert abs(sum(weight for _, weight in row['top10']) - row['sum_pct']) < 0.06
# R83. Independent registration and portfolio sources for each of the three Russian listings.
for t, weight in [('SBMX', 17.36), ('SBRB', 9.61), ('SBGB', 6.04)]:
    portfolio, = [r for r in portfolios if r['portfolio'] == t]
    assert portfolio['source'] == 'if_' + t and portfolio['top10'][0][1] == weight
    assert portfolio['as_of'] == '2026-10-30'
    assert all(w > 0 for _, w in portfolio['top10'])
    assert len({name for name, _ in portfolio['top10']}) == 10
# R80. Quarterly year-on-year percentages are not prices. Never fill gaps with zero.
history = read('research/house-index')
by_period = {(t['country'], t['segment'], t['period']): t for t in history}
assert len(by_period) == len(history) == 1125
for segment, n, locations in [('all', 567, 57), ('new', 274, 28), ('existing', 284, 29)]:
    points = [t for t in history if t['segment'] == segment]
    assert (len(points), len({t['country'] for t in points})) == (n, locations)
    for point in points:
        assert re.fullmatch('[A-Z]{2}', point['country']) and point['country'] not in {'XM', 'XW', 'EA', 'EU'}
        if segment != 'all':
            assert point['flag'] in (None, 'p', 'd')
            continue
        period = point['period']
        prior = by_period.get((point['country'], segment, str(int(period[:4])-1) + period[4:]))
        for field, growth in [('nominal_2010', 'yoy_pct'), ('real_2010', 'real_yoy_pct')]:
            assert point[field] > 0
            if prior:
                assert abs((point[field]/prior[field]-1)*100 - point[growth]) < 0.001
assert ('JP', 'all', '2026-Q1') not in by_period and ('PE', 'all', '2026-Q2') not in by_period
assert [by_period['LT', s, '2026-Q2']['yoy_pct'] for s in ('all', 'new', 'existing')] == [14.3393, 11.6, 15.3]
assert unique(read('research/rate-sources'), 'provider') == set(read('housing/rates'))
rules = read('research/credit-rules')
assert len(unique(rules, 'country')) == 25
assert all(m.startswith(r['country'] + '.') for r in rules for m in r['measures'])
access = read('research/broker-access')
assert all(r['countries'] == sorted(set(r['countries'])) for r in access)
assert {c for r in access if r['kind'] == 'unavailable' for c in r['countries']} == {'KZ','NZ','CA'}
# R101. Distinguish an unavailable application channel from an omitted territory
# or a form that does not admit US ETF purchases.
channels = read('research/schwab-access')
unique(channels, 'state')
direct = {k for k,row in read('geography/countries').items() if row.get('schwab')}
known = {c for r in access if r['broker'].startswith('Schwab') and r['kind']=='unavailable' for c in r['countries']} | {'SG'}
closed = next(r['codes'] for r in channels if r['state']=='redirect')
assert len(closed)==178 and closed['PH']==['RP','Philippines'] and closed['VE'][0]=='VE'
all_codes = [*known, *direct, *(k for r in channels for k in r.get('countries',r.get('codes',{})))]
assert len(all_codes)==len(set(all_codes))==249
assert set(all_codes)=={k for k,row in read('geography/countries').items() if row.get('selectable')}
# R143. Two public Schwab choices cover SJ, one form must never stand for both.
by_channel={r['state']:r for r in channels}
split=by_channel['two-forms']
assert split['countries']==['SJ'] and split['source']!=split['source2']
restricted=by_channel['restricted-form']
assert set(restricted['evidence'])==set(restricted['countries'])=={'IR','CU','SY','KP'}
assert set(restricted['evidence'].values())<=sources
assert {r['source2']for r in access if r['broker']=='Charles Schwab Singapore'}=={'sgOpenAccredited'}
# R144. A possible sub-custodian cannot be treated as full SIPC protection.
conditional=[r for r in access if r['kind']=='conditional_custody']
assert {tuple(r['countries'])for r in conditional}=={('JP',),('SG',)}
assert all(not r.get('scheme') and r.get('source2') and r['source2']!=r['source']for r in conditional)
assert not any(geography[r['countries'][0]].get('ibService') for r in conditional)
# R145. Two markets are not in the local funding tariff grid.
wire,=[r for r in access if r['broker']=='Hapi Securities LLC' and r['kind']=='wire']
assert wire['countries']==['JM','TT'] and wire['days']==[1,3]
assert wire['broker_receipt_usd']==0 and 'bank_fee' not in wire
local=set(read('portfolios/fees')['brokers']['HAPI']['transfers'])
assert {c for c,row in geography.items()if row.get('hapi')}-local==set(wire['countries'])
# R81. Distinguish the contracting entity, product class and an executable instrument.
assert {c for r in access if r['broker']=='Lightyear Europe AS' and r['kind']=='service' for c in r['countries']}=={'BE','LT'}
uk = [r for r in access if r['broker'] == 'Schwab UK']
assert {r['product'] for r in uk} == {'UCITS ETF', 'offshore mutual fund'}
assert all(r['kind'] == 'product_class' and 'isin' not in r for r in uk)
etf, = [r for r in uk if r['product'] == 'UCITS ETF']
assert etf['channel'] == 'phone' and etf['fee_usd'] == 50
assert {r.get('entity') for r in access if r.get('scheme') == 'FSCS'} == {'Lightyear UK Ltd', 'Trading 212 UK Ltd'}
assert len(unique([r for r in access if r.get('scheme') == 'CIPF'], 'entity')) == 5
print(f"{len(manifest)} sources, {len(portfolios)} portfolios, {len(history)} country/quarter observations")
# R62. Exercise the external checker's own path resolution even in the offline suite.
subprocess.run([sys.executable, '-B', str(DATA.parent / 'tests/sources/vanguard.py'), '--fixtures-only'],
               cwd=DATA, check=True)
print('Source keys, country pairs, model portfolios, links and historical ISIN references OK')

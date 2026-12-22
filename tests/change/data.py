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
assert len(unique(manifest, 'url')) == 280
for row in manifest:
    assert row['url'].startswith('https://') and re.fullmatch('[a-f0-9]{64}', row['sha256'])
for path in sorted((DATA / 'research').glob('*.json')):
    for row in read('research/' + path.stem):
        for key in ('source', 'source2'):
            if row.get(key):
                assert row[key] in sources, (path.stem, row[key])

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
assert unique(tax, 'site_id') == set(listings) - set('X03G IS0L IS0M IS0P IFRB EUNH IGLT CBU7 CS1 GRE XB4A IAEX SXR2 SAUS'.split()) - {'VAB','VSC','FWIA','IBCJ','VUKE_X'}
classes = read('research/fund-classes')
assert unique(classes, 'isin') == {row[1] for row in read('markets/lightyear').values()}
for row in classes:
    assert 0 < row['ter_pct'] < 1 and 1 <= row['priips'] <= 7
    assert row['distribution'] in ('Accumulating', 'Distributing')
portfolios = read('research/portfolios')
assert unique(portfolios, 'portfolio') == {x['portfolio'] for x in tax if x['portfolio']}
assert len(portfolios) == 41 and all(x['portfolio'] for x in tax)
for row in tax:
    assert funds['classes'][listings[row['site_id']]['isin']]['fund'] == row['portfolio']
for row in portfolios:
    assert set(row['site_ids'].split(', ')) == {t['site_id'] for t in tax if t['portfolio'] == row['portfolio']}
for key, n, subtotal in [('VAGF', 12395, 6133882887), ('CHSPI', 200, 5230208921), ('IGLS', 19, 2930758000),
                         ('SPOL', 16, 481298000), ('IMIB', 40, 129746000)]:
    row, = [r for r in portfolios if r['portfolio'] == key]
    assert (row['rows'], row['reported_subtotal'], row['difference']) == (n, subtotal, 0)
    assert round(subtotal * 100 / row['nav'], 6) == row['sum_pct']
for t in tax:
    if t['site_id'] in ('VAGS', 'VAGU', 'VAGF'):
        assert (t['portfolio'], t['hmrc_history'], t['dk_2026']) == ('VAGF', 1, 0)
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

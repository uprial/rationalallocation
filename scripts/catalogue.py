"""One authoritative inventory. Public exports omit archived products, never the evidence used for audits."""
from functools import lru_cache
import json
from pathlib import Path
import re
from research import rows

DATA = Path(__file__).resolve().parents[1] / 'data'


def load(name):
    return json.loads((DATA / name).read_text())


@lru_cache(maxsize=1)
def catalogue():
    archive = load('research/archive.json')
    stores = {name: load(name) for name in ('funds/listings.json', 'accounts/directory.json',
                                          'accounts/ir.json', 'sources/index.json')}
    listings = stores['funds/listings.json']
    brokers = stores['accounts/directory.json']
    ir = stores['accounts/ir.json']
    refs = stores['sources/index.json']
    for row in archive:
        if 'broker' in row:
            key = row['broker']
            if brokers['brokers'][key].get('route') or any(key in v for v in brokers['order'].values()):
                raise ValueError('Archived a live route ' + key)
            del brokers['brokers'][key]
        for key in row.get('listings', []):
            del listings['listings'][key]
        for c in row.get('banks', []):
            del ir['banks'][c]
            refs['banks'].pop(c+'0', None)
    if set(brokers['brokers']) != set(sum(brokers['order'].values(), [])):
        raise ValueError('Inactive broker outside the archive')
    for key in ('classes', 'funds'):
        ids = ({row['isin'] for row in listings['listings'].values()} if key == 'classes'
               else {row['fund'] for row in listings['classes'].values()})
        listings[key] = {k:v for k,v in listings[key].items() if k in ids}
    refs.pop('archive')
    # Preserve issue pages, proof and trading venue links reachable by the public catalogue.
    keep = set('ibsearchui lyMarkets lyLT lyBE lyLTEligibility hlidentity hlfees tdfees tdentry tdlist ingpage ingx'.split())
    keep.update(row['src'] for row in listings['classes'].values())
    for line in listings['listings'].values():
        keep.update(line.get(k) for k in ('proof','quote'))
    for b in brokers['brokers'].values():
        keep.update((b['market'],b['country']))
        keep.update(b.get('proofs',{}).values())
    keep.update(line.get('kid') for line in listings['listings'].values())
    keep.update(re.findall(r'\$instruments\.(\w+)',json.dumps([ir,refs['registers'],refs['planning'],load('portfolios/fees.json')])))
    refs['instruments'] = {k:v for k,v in refs['instruments'].items() if k in keep or
                            re.match(r'^(?:ly(?:LT)?|HL|SCH|STK|HAPI|stake)[A-Z]', k)}
    records = list(rows('matches'))
    # Never substitute a different listing, a future offer or a same-ISIN search result.
    for record in records:
        if record['match'] not in ('exact_listing', 'quote'):
            continue
        if record['site_id']=='CHSPI':
            assert 'CHSPI' not in listings['listings']
            continue
        if record['site_id']=='SGOV' and record['match']=='exact_listing':
            assert record['dealer_exclusions']
            continue
        row = listings['listings'][record['site_id']]
        if row['isin'] != record['isin'] or row['ticker'] != record['broker_symbol'] or (record['broker_ccy'] and row['ccy'] != record['broker_ccy']):
            raise ValueError('Historical contract changed: '+record['site_id'])
        if record['match']=='exact_listing':
            if row['venue'] != record['broker_venue'] or record['dealer_exclusions'] or not row.get('proof'):
                raise ValueError('Invalid dealing venue '+record['site_id'])
        elif not row.get('quote'):
            raise ValueError('Missing Fidelity quote')
    return stores


def public_input(name, payload):
    sources = catalogue()
    if name in sources:
        return json.dumps(sources[name],ensure_ascii=False,separators=(',',':'))
    if name in ('markets/lists.js','markets/venues.js','markets/contracts.js'):
        keys = set(sources['funds/listings.json']['listings'] if name=='markets/contracts.js'
                   else sources['accounts/directory.json']['brokers'])
        def keep(line):
            found = re.match(r'^\s*([A-Z0-9_]+):',line)
            return not found or found[1] in keys
        return '\n'.join(line for line in payload.splitlines() if keep(line))
    return payload

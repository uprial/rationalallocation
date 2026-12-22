"""Independent invariants for the public inputs. No generated reports or private downloads."""
from pathlib import Path
import json
import subprocess
import sys
import re
from urllib.parse import urlparse

DATA = Path(__file__).resolve().parents[2] / 'data'


def read(name):
    return json.loads((DATA / (name + '.json')).read_text(encoding='utf-8'))


def unique(rows, key):
    keys = [row[key] for row in rows]
    assert len(set(keys)) == len(keys), key
    return set(keys)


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
listings = read('funds/listings')
for row in read('research/matches'):
    assert row['isin'] == listings[row['site_id']]['isin'], row['site_id']
assert unique(read('research/fund-tax'), 'site_id') <= set(listings)
# R62. Exercise the external checker's own path resolution even in the offline suite.
subprocess.run([sys.executable, '-B', str(DATA.parent / 'tests/sources/vanguard.py'), '--fixtures-only'],
               cwd=DATA, check=True)
print('Source keys, country pairs, model portfolios, links and historical ISIN references OK')

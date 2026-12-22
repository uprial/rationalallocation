"""Independent invariants for the public inputs. No generated reports or private downloads."""
from pathlib import Path
import json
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
assert len(unique(manifest, 'url')) == 198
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
listings = read('funds/listings')
matches = read('research/matches')
assert len(matches) == len({(x['source'], x['product_id'], x['site_id']) for x in matches}) == 179
assert len({(x['source'], x['product_id']) for x in matches}) == 124
for row in matches:
    listing = listings[row['site_id']]
    for key, field in [('isin', 'isin'), ('symbol', 'ticker'), ('exchange', 'venue'), ('ccy', 'ccy')]:
        assert row[key] == listing[field], (row['site_id'], key)
assert unique(read('research/fund-tax'), 'site_id') <= set(listings)
# R62. Exercise the external checker's own path resolution even in the offline suite.
subprocess.run([sys.executable, '-B', str(DATA.parent / 'tests/sources/vanguard.py'), '--fixtures-only'],
               cwd=DATA, check=True)
print('Source keys, country pairs, model portfolios, links and historical ISIN references OK')

"""Общие проверки и происхождение локальных документов."""
import hashlib
import json
from pathlib import Path
import re
from lxml import html

DATA = Path(__file__).resolve().parents[2] / 'data'


def data(name):
    return json.loads((DATA / (name + '.json')).read_text(encoding='utf-8'))


ARCHIVE = {r['source']: r for r in data('research/sources')}
URLS = {k: v for group in data('sources/index').values() for k, v in group.items()
        if v.startswith('https://')}
URLS.update({k: r['url'] for k, r in ARCHIVE.items()})
URLS.update({
    'tde_custody': 'https://helpcentre.trading212.com/hc/en-us/articles/35702611292573-Trading-212-EU-GmbH-Custody',
    'seb_ee': 'https://www.seb.ee/en/private/loans/home-loan',
})


def require(condition, message):
    if not condition:
        raise ValueError(message)


def one(values, label):
    values = list(values)
    require(len(values) == 1, f'{label} — найдено {len(values)}, ожидалось одно значение')
    return values[0]


def extract(pattern, text):
    return one(re.finditer(pattern, text), pattern)


def norm(text):
    return ' '.join(text.split())


def page(body):
    tree = html.fromstring(body, parser=html.HTMLParser(encoding='UTF-8', no_network=True))
    for node in tree.xpath('//style|//script|//noscript'):
        node.drop_tree()
    return tree


def text(node):
    return norm(' '.join(node.itertext()))


def table(node):
    return [[text(c) for c in r.xpath('./th|./td')] for r in node.xpath('.//tr')]


def isin(code):
    if not re.fullmatch('[A-Z]{2}[A-Z0-9]{9}[0-9]', code or ''):
        return False
    digits = ''.join(str(int(c, 36)) for c in code)
    total = sum(sum(map(int, str(int(c) * (1 + i % 2)))) for i, c in enumerate(digits[::-1]))
    return total % 10 == 0


def listings():
    # Для старых справочников сохраняем исторические site_id. Рабочие реквизиты приоритетны.
    result = {k: dict(v, active=False) for k, v in data('research/matches')['listings'].items()}
    for key, row in data('funds/listings')['listings'].items():
        result[key] = dict(isin=row.get('isin'), symbol=row.get('ticker'), exchange=row.get('venue'),
                           ccy=row.get('ccy'), active=True)
    return result


class Source:
    def __init__(self, path):
        self.body = path.read_bytes()
        require(self.body, 'Пустой документ')
        self.meta = {}

    def identify(self, key, url=None):
        sha = hashlib.sha256(self.body).hexdigest()
        self.meta = dict(source=key, url=url or URLS[key], sha256=sha, origin='reference')
        if key in ARCHIVE:
            old = ARCHIVE[key]
            self.meta.update(archived=old['downloaded_utc'], same_bytes=sha == old['sha256'])
        return self.body

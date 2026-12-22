"""Read the public research archive as flat rows. No downloads or build required."""
from pathlib import Path
import argparse
import json
import sys

ARCHIVE = Path(__file__).resolve().parents[1] / 'data/research'


def distinct(pairs):
    row = {}
    for key, value in pairs:
        if key in row:
            raise ValueError(f'Duplicate JSON key: {key}')
        row[key] = value
    return row


def rows(name):
    data = json.loads((ARCHIVE / (name + '.json')).read_text(), object_pairs_hook=distinct)
    if name == 'review-2026-12':
        for section in ('archived','hl','funds','ca'):
            for key, record in data[section].items():
                yield dict(checked=data['checked'], section=section, id=key, **record)
    elif name == 'house-index':
        for series in data:
            fields = ('nominal_2010', 'yoy_pct', 'real_2010', 'real_yoy_pct') if series['segment'] == 'all' else ('yoy_pct', 'flag')
            for period, point in series.pop('quarters').items():
                yield dict(series, period=period, **dict(zip(fields, point, strict=True)))
    elif name == 'housing-official':
        for series in data:
            prices = series.pop('prices')
            for location, price in prices.items():
                yield dict(series, location=location, price=price)
    elif name == 'pairs':
        empty = dict(public_cases=0, opened_reports=0, evidence=None)
        for passport in data['passports'].values():
            unknown = passport['reports'].keys() - data['countries'].keys()
            if unknown:
                raise ValueError(f'Unknown countries: {unknown}')
        for country, details in data['countries'].items():
            for citizenship, passport in data['passports'].items():
                evidence = passport['reports'].get(country, empty)
                yield dict(details, country=country, citizenship=citizenship, source=passport['source'], **evidence)
    elif name == 'matches':
        used = set()
        for catalogue in data['catalogues']:
            for product_id, product in catalogue['products'].items():
                matches = product.pop('matches')
                if not matches:
                    raise ValueError(f'No matches: {product_id}')
                for site_id, match in matches.items():
                    used.add(site_id)
                    yield dict(product, source=catalogue['source'], broker=catalogue['broker'],
                               product_id=product_id, site_id=site_id, match=match, **data['listings'][site_id])
        if used != data['listings'].keys():
            raise ValueError('Unreferenced historical listings')
    else:
        yield from data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('table', choices=sorted(path.stem for path in ARCHIVE.glob('*.json')))
    json.dump(list(rows(parser.parse_args().table)), sys.stdout, ensure_ascii=False, indent=2)
    print()

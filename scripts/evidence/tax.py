"""Открытые списки Skattestyrelsen (XLSX) и HMRC (ODS)."""
from collections import defaultdict
from datetime import date, datetime
import io
import re
import zipfile

from lxml import etree

from core import data, isin, listings, norm, one, require


def elements(book, name, tag):
    with book.open(name) as stream:
        for _, node in etree.iterparse(stream, tag='{*}' + tag, events=('end',), resolve_entities=False,
                                       load_dtd=False, no_network=True):
            yield node
            node.clear()


def attribute(element, name, default=None):
    return next((v for k, v in element.items() if etree.QName(k).localname == name), default)


def danish(book, year):
    sheet = one((attribute(s, 'id') for s in elements(book, 'xl/workbook.xml', 'sheet')
                 if s.get('name') == str(year)), 'Лист ' + str(year))
    require(sheet, 'Нет ссылки на лист')
    target = one((r.get('Target') for r in elements(book, 'xl/_rels/workbook.xml.rels', 'Relationship')
                  if r.get('Id') == sheet), 'Файл листа')
    require(re.fullmatch(r'(?:/xl/)?worksheets/sheet[0-9]+\.xml', target), 'Неожиданный файл листа')
    strings = []
    if 'xl/sharedStrings.xml' in book.namelist():
        strings = [''.join(t.itertext()) for t in elements(book, 'xl/sharedStrings.xml', 'si')]
    header = False
    for row in elements(book, target.lstrip('/') if target.startswith('/') else 'xl/' + target, 'row'):
        fields = {}
        for cell in row.findall('{*}c'):
            col = cell.get('r','').rstrip('0123456789')
            value = cell.findtext('{*}v', '')
            if cell.get('t') == 's':
                value = strings[int(value)]
            elif cell.get('t') == 'inlineStr':
                value = ''.join(cell.itertext())
            fields[col] = norm(value)
        if not header:
            require(fields.get('B') == 'ISIN-kode/-Code', 'Проверьте колонку ISIN Skattestyrelsen')
            header = True
        elif isin(fields.get('B')):
            yield fields['B'], dict(share_class=fields.get('C'), subfund=fields.get('F'))


def hmrc(book):
    header = False
    for row in elements(book, 'content.xml', 'table-row'):
        values = []
        for cell in row:
            count = int(attribute(cell, 'number-columns-repeated', '1'))
            value = attribute(cell, 'date-value') or norm(''.join(cell.itertext()))
            values.extend([value] * min(9, count))
            if len(values) >= 9:
                break
        if not header:
            require(len(values) >= 9 and values[5] == 'ISIN No' and 'with effect from' in values[7]
                    and 'Ceased' in values[8], 'Проверьте поля и даты HMRC')
            header = True
        elif len(values) >= 6 and isin(values[5]):
            require(len(values) >= 8, 'Нет поля даты HMRC')
            yield values[5], dict(ref=values[3], effective=values[7], ceased=values[8] if len(values) > 8 else '')


def overlap(record, year):
    def as_date(raw):
        if raw.lower() in ('','no data'):
            return None
        return datetime.strptime(raw, '%d/%m/%Y').date() if '/' in raw else date.fromisoformat(raw)
    start, end = map(as_date, (record['effective'], record['ceased']))
    require(not (start and end and end < start), 'Даты HMRC противоречат друг другу')
    if not start:
        return None
    return start.year <= year and (end is None or end.year >= year)


def tax_list(args, source):
    dk = args.adapter == 'dklist'
    catalogue = listings()
    targets = args.isin or sorted({r['isin'] for r in catalogue.values() if isin(r['isin'])})
    require(all(isin(t) for t in targets) and len(targets) == len(set(targets)), 'Проверьте список ISIN')
    entries = {code: [] for code in targets}
    with zipfile.ZipFile(io.BytesIO(source.identify(args.adapter))) as book:
        count = 0
        for code, row in (danish(book, args.year) if dk else hmrc(book)):
            count += 1
            if code in entries:
                entries[code].append(row)
        require(count, 'Нет корректных ISIN в файле')
    field = f'dk_{args.year}' if dk else 'hmrc_history'
    old = defaultdict(dict)
    for r in data('research/fund-tax'):
        if r['site_id'] in catalogue and field in r:
            old[catalogue[r['site_id']]['isin']][r['site_id']] = r[field]
    classes = []
    for code, records in entries.items():
        status = 'listed' if records else 'not_found'
        if records and not dk:
            periods = [overlap(row, args.year) for row in records]
            status = 'period_overlap' if any(periods) else ('unknown_dates' if None in periods else 'outside_period')
        classes.append(dict(isin=code, status=status, rows=records, previous=old[code], field=field,
                            differences=[k for k, v in old[code].items() if v is not None and v != bool(records)]))
    return dict(country='DK' if dk else 'GB', year=args.year, classes=classes, tax_rate=None)

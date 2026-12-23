"""Повторить извлечение из публичных документов. Запись только в stdout."""
import argparse
import csv
from datetime import date
import json
from pathlib import Path
import subprocess
from urllib.parse import urlsplit
import zipfile

from lxml import etree

from core import Source, require
from brokers import catalogue, access, custody
from fees import tariff
from research import holdings, offers, dvf, mortgages, credit, regulation
from tax import tax_list

ADAPTERS = {
    'bolcat': catalogue, 'trading': catalogue, 'access': access, 'custody': custody,
    **{k: tariff for k in ('t212fx', 't212fees', 'ingx', 'ibfees', 'hlfees', 'tdfees', 'bolpdf')},
    'holdings': holdings, 'offers': offers, 'dvf': dvf, 'mir_ecb': mortgages, 'credit': credit,
    'dklist': tax_list, 'ukmaster': tax_list, 'ruact': regulation, 'byact': regulation,
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('adapter', choices=ADAPTERS)
    parser.add_argument('files', nargs='+', type=Path, help='Порядок файлов описан в scripts/evidence/README.md')
    parser.add_argument('--checked', type=date.fromisoformat, required=True, help='Дата проверки YYYY-MM-DD')
    parser.add_argument('--year', type=int, help='Год для DVF и налогового списка')
    parser.add_argument('--isin', action='append', help='Класс для налогового списка, можно повторять')
    parser.add_argument('--period', help='Месяц MIR в виде YYYY-MM')
    parser.add_argument('--district', help='Округ Кипра для Bazaraki')
    parser.add_argument('--amount', help='Объём контрольной операции в валюте тарифа')
    parser.add_argument('--previous', type=Path, help='Прежний отчёт для каталога, цен жилья или регламента')
    parser.add_argument('--url', action='append', help='Публичный HTTPS-адрес, по одному для каждого файла')
    args = parser.parse_args()
    action = ADAPTERS[args.adapter]
    try:
        for option, allowed in [('year', (dvf, tax_list)), ('isin', (tax_list,)), ('period', (mortgages,)),
                                ('district', (offers,)), ('amount', (tariff,)), ('previous', (catalogue, regulation, offers, dvf))]:
            if action not in allowed:
                require(getattr(args, option) is None, f'Для {args.adapter} не применяется --{option}')
        if action in (dvf, tax_list):
            require(args.year and 1900 <= args.year <= 2100, 'Укажите --year YYYY')
        if args.previous:
            args.previous = json.loads(args.previous.read_text(encoding='utf-8'))
            require(args.previous['adapter'] == args.adapter, 'Нужен прежний отчёт того же типа')
        n = {access: 3, custody: 3, credit: 2}.get(action, 1)
        require(len(args.files) == n or (action == holdings and len(args.files) == 2),
                f'Для {args.adapter} нужно {n} документов' + (' или 2' if action == holdings else ''))
        sources = [Source(p) for p in args.files]
        report = action(args, *sources)
        if args.url:
            for src, url in zip(sources, args.url, strict=True):
                parts = urlsplit(url)
                require(parts.scheme == 'https' and parts.hostname and parts.username is None, 'Нужен публичный HTTPS-адрес')
                src.meta.update(url=url, origin='provided')
        if args.previous and action in (offers, dvf):
            for field in ('country', 'kind', 'ccy', 'district' if action == offers else 'commune'):
                require(args.previous[field] == report[field], 'Несопоставимые выборки')
            report['previous_period'] = args.previous['period']
            report['difference_m2'] = round(report['median_m2'] - args.previous['median_m2'], 2)
        print(json.dumps(dict(adapter=args.adapter, checked=args.checked.isoformat(),
                              documents=[s.meta for s in sources], **report),
                         indent=2, ensure_ascii=False, allow_nan=False))
    except (ValueError, KeyError, TypeError, IndexError, OSError, ArithmeticError, csv.Error, zipfile.BadZipFile,
            etree.LxmlError, subprocess.SubprocessError) as error:
        parser.error(str(error))


if __name__ == '__main__':
    main()

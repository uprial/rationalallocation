"""Reconcile the dated mortgage inputs with central bank series and Freddie Mac."""
from web_fetch import public_document, parse_public_json
from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import datetime
import io
import json
from pathlib import Path
import subprocess
from lxml import html

root = Path(__file__).resolve().parents[2] / 'data'


def read(name):
    return json.loads((root / (name + '.json')).read_text())


sources = {r['source']: r['url'] for r in read('research/sources')}
refs = {r['provider']: r for r in read('research/rate-sources')}


def download(item):
    provider, group = item
    month, markets = group['period'], group['markets']
    # Use FRED for the historical PMMS date rather than the rolling Freddie Mac headline.
    ref = refs[provider]
    url = sources[ref.get('source2', ref['source'])]
    request = ['curl', '-fsSL', '--proto', '=https', '--proto-redir', '=https',
               '--max-time', '65', '--retry', '2', '--max-filesize', '6000000', url]
    data = public_document(request)
    if provider == 'ECB':
        rows = list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
        for country, (unit, rate) in markets.items():
            key = f'MIR.M.{country}.B.A2C.A.R.A.2250.{unit}.N'
            values = [float(x['OBS_VALUE']) for x in rows if x['KEY'] == key and x['TIME_PERIOD'] == month]
            assert values == [rate], (country, key, values, rate)
        return len(markets)
    (country, (_, rate)), = markets.items()
    if provider == 'Banxico':
        assert (country, markets[country][0]) == ('MX','MXN')
        doc=html.fromstring(data)
        table,=doc.xpath('//table[contains(@id,"_SF43426")]')
        assert 'Nominal interest rate' in doc.text_content() and not group.get('effective')
        labels,values=table.xpath('.//tr')
        stamp=datetime.strptime(month,'%Y-%m').strftime('%b %Y')
        period=[' '.join(col.text_content().split()) for col in labels.xpath('./th|./td')]
        actual=float(values.xpath('./td')[period.index(stamp)].text_content().strip())
    elif provider == 'BCE':
        assert (country, markets[country][0]) == ('EC','USD') and group['effective']
        stamp=datetime.strptime(month,'%Y-%m')
        assert 'TasasVigentes'+stamp.strftime('%m%Y') in url
        name='Enero Febrero Marzo Abril Mayo Junio Julio Agosto Septiembre Octubre Noviembre Diciembre'.split()[stamp.month-1]
        rows=[' '.join(r.text_content().split()) for r in html.fromstring(data).xpath('//tr')]
        start=next(i for i,row in enumerate(rows) if row.startswith('1. TASAS') and 'EFECTIVAS REFERENCIALES' in row)
        assert any(row==f'{name} {stamp.year}' for row in rows[:start])
        value,=[row.split()[1] for row in rows[start:] if row.startswith('Inmobiliario ') and len(row.split())==2]
        actual=float(value.replace(',','.'))
    elif provider == 'BCRP':
        assert (country, markets[country][0]) == ('PE','PEN') and group['effective']
        # R142. BCRP sometimes returns an empty page with HTTP 200.
        # Ask the same bank for the selected period alone. Series, labels, date and
        # annual effective rate must still pass all the checks below.
        stamp=datetime.strptime(month,'%Y-%m')
        prev=stamp.replace(day=1).toordinal()-1
        start=datetime.fromordinal(prev).strftime('%Y-%m')
        assert url.endswith(f'/PN07848NM/json/{start}/{month}/esp')
        def refetch():
            return public_document([*request[:-1],url.replace(f'/{start}/',f'/{month}/')])
        body=parse_public_json(data,refetch)
        series,=body['config']['series']
        assert '/PN07848NM/' in url and 'efectivos anuales' in series['name'] and series['name'].endswith('MN - Hipotecario')
        abbr='Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic'.split()[stamp.month-1]
        record,=[r for r in body['periods'] if r['name']==f'{abbr}.{stamp.year}']
        value,=record['values']
        actual=float(value)
    elif provider == 'BCB':
        assert country=='BR' and markets[country][0]=='BRL'
        assert 'bcdata.sgs.20774/' in url
        day=datetime.strptime(month,'%Y-%m').strftime('01/%m/%Y')
        row,=[r for r in json.loads(data) if r['data']==day]
        actual=float(row['valor'])
    elif provider == 'SSB':
        series=json.loads(data)
        assert markets.keys()=={'NO'} and markets[country][0]=='NOK'
        labels={key:col['category']['label'] for key,col in series['dimension'].items()}
        period=month.replace('-','M')
        assert labels=={'Utlanstype':{'70':'Repayment loans secured on dwellings'},
                        'Sektor':{'04b':'Households'},
                        'ContentsCode':{'RenterNyeUtlan':'Interest rates on new loans'},
                        'Tid':{period:period}}
        actual,=series['value']
    elif provider == 'BoC':
        body = json.loads(data)
        key = 'V122667781'
        assert body['seriesDetail'][key]['label'] == 'Residential mortgages, uninsured, Total'
        row, = [x for x in body['observations'] if x['d'] == month + '-01']
        actual = float(row[key]['v'])
    elif provider == 'PMMS':
        row, = [x for x in csv.DictReader(io.StringIO(data.decode())) if x['observation_date'] == month]
        actual = float(row['MORTGAGE30US'])
    else:
        page = html.fromstring(data, parser=html.HTMLParser(encoding='UTF-8'))
        date = datetime.strptime(month, '%Y-%m')
        if provider == 'BoE':
            body = ' '.join(page.text_content().split())
            assert date.strftime('%B %Y') in body
            assert f'newly drawn mortgages increased to {rate:.2f}% in {date:%B}' in body
            return 1
        tables = page.xpath('//table')
        def cells(table):
            return [[' '.join(c.text_content().split()) for c in r.xpath('./th|./td')] for r in table.xpath('.//tr')]
        if provider == 'RBA':
            table, = [t for t in tables if 'Housing and Business Rates' in t.text_content()]
            assert date.strftime('%B %Y') in table.text_content(), 'Update monthly RBA F6 data'
            rows = cells(table)
            assert 'New loans' in rows[0][2]
            index = next(i for i, row in enumerate(rows) if row and row[0] == 'Owner-occupier')
            assert 'Principal-and-interest' in rows[index+1][0]
            actual = float(rows[index+1][2])
        else:
            assert provider == 'RBNZ'
            table, = [t for t in tables if 'New weighted average residential mortgage' in t.text_content()]
            rows = cells(table)
            col = rows[1].index(date.strftime('%b %Y'))
            row, = [r for r in rows if r and r[0] == '2 years']
            actual = float(row[col])
    assert rate == actual, (country, rate, actual)
    return 1


with ThreadPoolExecutor(max_workers=6) as pool:
    count = sum(pool.map(download, read('housing/rates').items()))
assert count == 37
print('Mortgage observations verified by date, series and currency:', count)

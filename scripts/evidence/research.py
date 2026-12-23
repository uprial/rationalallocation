"""Доли активов, сделки, предложения, кредитование и точечные ограничения."""
from collections import Counter, defaultdict
import csv
from datetime import date, datetime
import hashlib
import io
import json
import math
import re
from statistics import median

from core import DATA, data, extract, isin, norm, one, page, require, table, text


def csv_rows(body):
    return io.StringIO(body.decode('utf-8-sig'), newline='')


def daily(source):
    rows = csv.reader(csv_rows(source.body))
    title = next(rows)[0]
    if title == 'Betashares Portfolio Holdings':
        meta = {r[0]:r[1] for r in rows if len(r) == 2 and r[0] and r[0] in ('Fund ASX Code','Date')}
        ticker = meta['Fund ASX Code']
        require(ticker in ('BGBL','A200','AAA','OZBD'), 'Нет привязки к фонду Betashares')
        day = date.fromisoformat(meta['Date'])
        source.identify('asset' + ticker + '0')
    else:
        ticker = {'iShares MSCI Germany ETF':'EWG', 'iShares MSCI United Kingdom ETF':'EWU',
                  'iShares 0-3 Month Treasury Bond ETF':'SGOV'}[title]
        label, stamp = next(rows)
        require(label == 'Fund Holdings as of', 'Нет даты iShares')
        day = datetime.strptime(stamp, '%b %d, %Y').date()
        source.identify('csv' + ticker)
    rows = csv.reader(csv_rows(source.body))
    header = next((r for r in rows if 'Name' in r and 'Weight (%)' in r), None)
    require(header and ('Asset Class' in header or {'Issuer','Maturity Date','Coupon (%)'} <= set(header)), 'Нет столбцов позиций')
    items = []
    for row in rows:
        if len(row) <= 1:
            break
        item = dict(zip(header, row, strict=True))
        code = item.get('ISIN')
        identity = None
        if isin(code):
            identity = ('isin',code)
        elif item.get('Asset Class') in ('Equity','Equities') and item['Name'] and item.get('Ticker'):
            identity = ('equity', item['Ticker'], norm(item['Name']), item.get('Location',item.get('Country')))
        elif all(item.get(k) for k in ('Ticker','Issuer','Maturity Date','Coupon (%)')):
            identity = ('bond', item['Ticker'], item['Issuer'], item['Maturity Date'], item['Coupon (%)'])
        items.append((item['Name'] or item.get('Ticker'), identity, item['Weight (%)']))
    return ticker, day, items


def top_ten(source):
    tree = page(source.body)
    title = text(one(tree.xpath('//title'), 'Название фонда'))
    ticker = {'FTSE Canada All Cap Index ETF | Vanguard Canada':'VCN',
              'FTSE Global All Cap ex Canada Index ETF | Vanguard Canada':'VXC'}[title]
    source.identify('fund' + ticker)
    node = one((t for t in tree.xpath('//table') if 'Holding name' in text(t)), 'Top 10')
    section = next((text(t) for t in node.iterancestors() if 'Top 10 Holdings As at' in text(t)), '')
    day = datetime.strptime(extract(r'Top 10 Holdings As at (\w+ \d+ \d{4})', section)[1], '%b %d %Y').date()
    header, *rows = table(node)
    require(len(rows) == 10 and header[:2] == ['Holding name','% of market value'], 'Ожидалось 10 позиций')
    items = []
    for row in rows:
        require(row[0] and row[1].endswith('%'), 'Не установлена доля позиции')
        items.append((row[0], ('name',row[0], row[3] if len(row)>3 else ''), row[1][:-1]))
    return ticker, day, items


def holdings(args, *sources):
    archive = {r['source']:r for r in data('research/portfolios') if 'source' in r}
    results, weights = [], []
    for source in sources:
        partial = source.body.lstrip().startswith(b'<')
        ticker, day, items = (top_ten if partial else daily)(source)
        require(items and day <= args.checked, 'Проверьте состав и дату отчёта')
        summary = defaultdict(float)
        total = missing = unmatched = 0
        positions = []
        for name, key, raw in items:
            positions.append(dict(security=name, identifier=key, weight_pct=None))
            if raw in ('','-'):
                missing += 1
                continue
            weight = float(raw)
            require(math.isfinite(weight), 'Некорректная доля')
            positions[-1]['weight_pct'] = weight
            total += weight
            if key is not None:
                summary[key] += weight
            else:
                unmatched += 1
        require(missing < len(items), 'Нет ни одной известной доли')
        weights.append(summary)
        old = archive[source.meta['source']]
        results.append(dict(portfolio=ticker, as_of=day.isoformat(), rows=len(items), sum_pct=round(total,6),
                            positions=positions, scope='top10' if partial else 'daily', missing_weights=missing, unkeyed=unmatched,
                            before={key:old[key] for key in ('rows','sum_pct','as_of')}))
    overlap = None
    if len(results) == 2:
        left, right = weights
        same_day = results[0]['as_of'] == results[1]['as_of']
        common = defaultdict(float)
        comparable = bool(same_day and left and right)
        if comparable:
            for key in sorted(left.keys() & right.keys()):
                common[key[0]] += max(0, min(left[key],right[key]))
        overlap = dict(same_date=same_day, lower_bound_pct=round(sum(common.values()),6) if comparable else None,
                       by_identifier_pct={k:round(v,6) for k,v in common.items()})
    return dict(portfolios=results, overlap=overlap)


def price_per_m2(price, area):
    try:
        price, area = float(price), float(area)
    except (TypeError, ValueError):
        return None
    if min(price,area) > 0 and math.isfinite(price) and math.isfinite(area):
        return price/area


def offers(args, source):
    keys = {'Nicosia':'cyflat', 'Limassol':'cyflat2', 'Larnaca':'cyflatL', 'Paphos':'cyflat4', 'Famagusta':'cyflat5'}
    require(args.district in keys, 'Выберите --district из ' + ', '.join(keys))
    key = keys[args.district]
    raw = source.identify(key).decode('utf-8').replace(r'\"','"')
    seen = {}
    for match in re.finditer(r'\{\s*"id"\s*:\s*\d+,\s*"title"\s*:',raw):
        try:
            ad, _ = json.JSONDecoder().raw_decode(raw, match.start())
        except json.JSONDecodeError:
            continue
        if ad.get('currency') != 'EUR' or not (ad.get('location') or '').startswith(args.district):
            continue
        if not re.search('(?:apartment|penthouse|flat|studio) for sale', ad['title'], re.I):
            continue
        sizes = [item['text'][:-2] for item in ad.get('features',[]) if re.fullmatch(r'\d+(?:\.\d+)? m²', item.get('text',''))]
        value = price_per_m2(ad.get('price_without_currency'), sizes[0]) if len(sizes) == 1 else None
        if value is not None:
            require(seen.setdefault(ad['id'], value) == value, 'Разная цена у одного объявления')
    require(len(seen) >= 5, 'Меньше пяти уникальных объявлений')
    coverage = one((r for r in data('research/housing-coverage') if r['source'] == key), key)
    period = source.meta['archived'][:10] if source.meta['same_bytes'] else args.checked.isoformat()
    return dict(kind='offer', country='CY', district=args.district, period=period, ccy='EUR',
                median_m2=round(median(seen.values()),2), sample=len(seen), coverage=coverage)


def dvf(args, source):
    rows = list(csv.DictReader(csv_rows(source.body)))
    require(rows and all(r['id_mutation'] for r in rows), 'Нет идентификатора сделки DVF')
    dept, code, name = one({(r['code_departement'],r['code_commune'],r['nom_commune']) for r in rows}, 'Коммуна')
    require(re.fullmatch('[0-9A-Z]{2,3}',dept) and re.fullmatch('[0-9A-Z]{5}',code), 'Некорректный код коммуны')
    source.identify('dvf', f'https://files.data.gouv.fr/geo-dvf/latest/csv/{args.year}/communes/{dept}/{code}.csv')
    counts = Counter(r['id_mutation'] for r in rows)
    values = []
    for row in rows:
        if (counts[row['id_mutation']] == 1 and date.fromisoformat(row['date_mutation']).year == args.year
                and row['nature_mutation'] == 'Vente' and row['type_local'] == 'Appartement'):
            value = price_per_m2(row['valeur_fonciere'], row['surface_reelle_bati'])
            if value is not None:
                values.append(value)
    require(values, 'Нет одиночных продаж квартир за год')
    return dict(kind='sale', country='FR', commune=code, location=name, period=args.year, ccy='EUR',
                median_m2=round(median(values),2), sample=len(values))


def mortgages(args, source):
    rates = data('housing/rates')['ECB']
    period = args.period or rates['period']
    date.fromisoformat(period+'-01')
    rows = list(csv.DictReader(csv_rows(source.identify('mir_ecb'))))
    observations, missing = [], []
    for country, (currency, value) in rates['markets'].items():
        key = f'MIR.M.{country}.B.A2C.A.R.A.2250.{currency}.N'
        samples = [r for r in rows if r['KEY'] == key and r['TIME_PERIOD'] == period]
        if not samples:
            missing.append(country)
            continue
        sample = one(samples, key)
        actual = float(sample['OBS_VALUE'])
        require(math.isfinite(actual) and sample.get('OBS_STATUS','A') == 'A', 'Нужна сверка статуса ' + key)
        observations.append(dict(country=country, ccy=currency, key=key, before=value, after=actual,
                                 difference_pp=round(actual-value,6)))
    require(observations, 'Нет сопоставимых ипотечных ставок за месяц')
    return dict(period=period, previous_period=rates['period'], unit='annual_percent',
                observations=observations, missing=missing)


def credit(args, regulator, bank):
    rules = text(page(regulator.identify('lv_EE')))
    terms = text(page(bank.identify('seb_ee')))
    require('Eesti Pank' in rules and 'SEB' in terms and 'Home loan' in terms, 'Проверьте документы Эстонии')
    regulation = dict(ltv=int(extract(r'LTV ratio may not exceed (\d+)%',rules)[1]),
                      guaranteed_ltv=int(extract(r'with a state guarantee can be up to (\d+)%',rules)[1]),
                      dsti=int(extract(r'DSTI ratio may not exceed (\d+)%',rules)[1]),
                      stressMin=float(extract(r'or an annual rate of ([\d.]+)%, whichever is higher',rules)[1]),
                      maxYears=int(extract(r'maximum permitted maturity of a housing loan contract is (\d+) years',rules)[1]),
                      quarterly_exceptions_pct=int(extract(r'up to (\d+)% of the amount of housing loans issued',rules)[1]))
    lender = dict(down=int(extract(r'Self-financing from (\d+)% or an additional collateral',terms)[1]),
                  maxYears=int(extract(r'Loan repayment term up to (\d+) years',terms)[1]),
                  alternative='additional collateral')
    block = extract(r'\bEE:\{([^}]+)\}',(DATA/'housing/assumptions.js').read_text(encoding='utf-8'))[1]
    model = {k:float(v) for k,v in re.findall(r'(down|maxYears|stressMin):([\d.]+)',block)}
    require(model.keys() == {'down','maxYears','stressMin'}, 'Проверьте допущения по Эстонии')
    return dict(country='EE', regulator=regulation, bank=lender, model=model,
                regulator_down_if_value_equals_price=100-regulation['ltv'],
                bank_differences=[field for field in ('down','maxYears') if model[field] != lender[field]])


def regulation(args, source):
    key = args.adapter
    tree = page(source.identify(key))
    identifier = '32014R0833' if key == 'ruact' else '32006R0765'
    raw = extract(identifier+r' — EN — (\d{2}\.\d{2}\.\d{4})', text(one(tree.xpath('//title'),key)))[1]
    edition = datetime.strptime(raw,'%d.%m.%Y').date().isoformat()
    rules = []
    previous = {r['article']:r for r in args.previous['rules']} if args.previous else {}
    for old in data('research/rules'):
        if old['source'] != key:
            continue
        code = old['article'].split()[-1]
        node = one(tree.xpath('//*[@id=$id]', id='art_'+code), old['article'])
        paragraphs = [text(x) for x in node.xpath('./div')]
        require(paragraphs and 'shall be prohibited' in paragraphs[0], 'Проверьте операцию ' + code)
        exceptions = [s for s in paragraphs if 'shall not apply' in s]
        require(exceptions, 'Перепроверьте исключения ' + code)
        sha = hashlib.sha256('\n'.join(paragraphs).encode()).hexdigest()
        before = previous.get(old['article'])
        changed = before['sha256'] != sha if before else None
        rules.append(dict(article=old['article'], operation=old['operation'], scope=old['scope'],
                          provisions=paragraphs, exceptions=exceptions, sha256=sha, changed=changed,
                          previous_rule=old['rule'], previous_exception=old['exception'],
                          previous_edition=old['edition'], edition_changed=edition != old['edition']))
    require(rules, 'Нет статей в архиве')
    return dict(jurisdiction='EU', edition=edition, rules=rules, account_access=None)

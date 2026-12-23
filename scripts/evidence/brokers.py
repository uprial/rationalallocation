"""Проверка каталогов, договорных лиц, защиты и хранения."""
from collections import defaultdict
import json
import re

from core import data, extract, isin, listings, one, page, require, table, text


def bolero(body):
    ambiguous = {r.get('currency') for r in data('geography/countries').values()} | {'ACC','DIST','DIS','ETF','UCITS'}
    for node in page(body).xpath('//table'):
        rows = table(node)
        require(len(rows) >= 2 and rows[0] == ['Nom', 'Code ISIN'], 'Проверьте все заголовки Playlist Bolero')
        for label, code in rows[1:]:
            require(isin(code), 'Нет корректного ISIN Bolero')
            ticker = re.search(r'\(([A-Z0-9.\-]{1,14})\)$', label)
            # USD ACC в названии относится к классу фонда.
            yield code, dict(isin=code, broker_symbol=ticker[1] if ticker and ticker[1] not in ambiguous else None,
                             broker_ccy=None, broker_venue=None, dealer_exclusions=None,
                             broker_market_code=None, name=label, subclasses=None,
                             type='ETF' if re.search(r'\bETF\b', label, re.I) else None)


def trading(body):
    source = body.decode('utf-8-sig')

    def collection(key):
        start = extract(r'"' + key + r'"\s*:\s*(?=\[)', source).end()
        return json.JSONDecoder().raw_decode(source, start)[0]

    venues = {}
    for entry in collection('workingSchedules'):
        require(entry['id'] not in venues, 'Повторён exchangeId')
        venues[entry['id']] = entry
    for item in collection('instruments'):
        market = venues.get(item.get('exchangeId'), {})
        limits = item.get('dealerExclusions')
        require(limits is None or isinstance(limits, list), 'Неизвестный формат dealerExclusions')
        yield item['ticker'], dict(isin=item.get('isin'), broker_symbol=item.get('shortName'),
                                   broker_ccy=item.get('currency'), broker_venue=market.get('readableCaption'),
                                   broker_market_code=market.get('countryCode'),
                                   dealer_exclusions=','.join(limits) if limits is not None else None,
                                   isaIneligible=item.get('isaIneligible'), sippIneligible=item.get('sippIneligible'),
                                   maxOpenLong=item.get('maxOpenLong'), type=item.get('type'),
                                   name=item.get('fullName'), subclasses=item.get('subclasses'))


def catalogue(args, source):
    key = args.adapter
    archive = one((c for c in data('research/matches')['catalogues'] if c['source'] == key), key)
    old = archive['products']
    index = defaultdict(dict)
    for site_id, listing in listings().items():
        if listing['isin']:
            index[listing['isin']][site_id] = listing
    products, matches, seen, codes = {}, [], set(), set()
    active = {code for code, rows in index.items() if any(r['active'] for r in rows.values())}
    discovery = []
    invalid = 0
    parse = bolero if key == 'bolcat' else trading
    for product_id, candidate in parse(source.identify(key)):
        require(product_id and product_id not in seen, 'Пропущен или повторён product_id')
        seen.add(product_id)
        code = candidate['isin']
        if not isin(code):
            invalid += 1
            continue
        codes.add(code)
        # В разделе ETF есть также биржевые товары, ETP и продукты с плечом.
        if (code not in active and candidate['type'] == 'ETF' and candidate['name']
                and (key == 'bolcat' or candidate['subclasses'] in (['EQUITY_FUNDS'], ['FIXED_INCOME_FUNDS']))):
            discovery.append(dict(source=key, broker=archive['broker'], product_id=product_id, **candidate))
        if key == 'trading' and code not in index and product_id not in old:
            continue
        products[product_id] = candidate
        for site_id, listing in index.get(code, {}).items():
            quote = tuple(candidate[x] for x in ('broker_symbol', 'broker_venue', 'broker_ccy'))
            match = 'playlist' if key == 'bolcat' else 'isin_only'
            if all(quote):
                match = 'exact_listing' if quote == (listing['symbol'], listing['exchange'], listing['ccy']) else 'other_listing'
            matches.append(dict(source=key, broker=archive['broker'], site_id=site_id, product_id=product_id,
                                **listing, **{k: v for k, v in candidate.items() if k != 'isin'},
                                match=match, order_note=None, effective_from=None))
    require(codes, 'В каталоге нет корректных ISIN')
    if args.previous:
        old = args.previous['products']
    changed = {}
    for pid in sorted(products.keys() & old.keys()):
        delta = {}
        for k, value in products[pid].items():
            if k not in old[pid]:
                continue
            before = old[pid][k]
            if not args.previous and key == 'bolcat' and before == '':
                before = None
            if before != value:
                delta[k] = dict(before=before, after=value)
        if delta:
            changed[pid] = delta
    # Архив хранит только пересечения с сайтом. Для полного Bolero нужен прежний отчёт.
    comparable = set(products) if args.previous else {r['product_id'] for r in matches}
    return dict(archive_counts=one((r for r in data('research/broker-lists') if r['source'] == key), key),
                listings=len(seen), distinct_isin=len(codes), invalid_isin=invalid,
                compared_with=args.previous['checked'] if args.previous else 'data/research/matches.json',
                products=products, matches=matches, changed=changed, discovery=discovery,
                new=sorted(comparable - old.keys()), missing=sorted(old.keys() - products.keys()),
                account_access=None)


# Отдельный словарь названий из документов. Незнакомая страна требует сверки.
COUNTRIES = dict(item.split('=', 1) for item in (
    'United Kingdom=GB|Ghana=GH|Mexico=MX|Serbia=RS|Angola=AO|Gibraltar=GI|Moldova=MD|Tanzania=TZ|'
    'Bahrain=BH|Guernsey=GG|North Macedonia=MK|Thailand=TH|Bolivia=BO|Honduras=HN|Oman=OM|Uganda=UG|'
    'Colombia=CO|Isle of Man=IM|Peru=PE|United Arab Emirates=AE|Ecuador=EC|Jersey=JE|Philippines=PH|'
    'Zambia=ZM|El Salvador=SV|Kuwait=KW|Qatar=QA|Bulgaria=BG|Lithuania=LT|Croatia=HR|Malta=MT|'
    'Czech Republic=CZ|Poland=PL|Estonia=EE|Republic of Cyprus=CY|Cyprus (Republic)=CY|Greece=GR|Romania=RO|'
    'Hungary=HU|Slovakia=SK|Italy=IT|Slovenia=SI|Latvia=LV|Australia=AU|Germany=DE|Luxembourg=LU|'
    'Austria=AT|Netherlands=NL|Denmark=DK|Norway=NO|Finland=FI|Portugal=PT|France=FR|Spain=ES|Iceland=IS|'
    'Sweden=SE|Ireland=IE|Switzerland=CH|Liechtenstein=LI|French Guiana=GF|Guadeloupe=GP|Martinique=MQ|'
    'Mayotte=YT|Réunion=RE|Belgium=BE').split('|'))


def panels(tree):
    for div in tree.xpath('//article//div[@class="panel"]'):
        require(div.getprevious() is not None, 'Панель без названия')
        yield text(div.getprevious()), div


def access(args, countries, protection, lightyear):
    directory = data('accounts/directory')['entities']
    aliases = {'Trading 212 UK Ltd': 'TUK', 'Trading 212 Markets Ltd': 'TCY',
               'Trading 212 EU GmbH': 'TDE', 'Trading 212 AU PTY Ltd': None}
    tree = page(countries.identify('t212'))
    require('country of residence' in text(tree), 'Не установлено основание списка Trading 212')
    observed = {}
    for title, div in panels(tree):
        entity = aliases[title.rstrip('.')]
        for cell in div.xpath('.//td'):
            name = text(cell)
            if not name:
                continue
            names = [name]
            if name == 'France & Overseas*':
                overseas = extract(r'France & Overseas includes ([^.]+)\.', text(tree))[1]
                names = ['France'] + re.split(', | and ', overseas)
            for place in names:
                code = COUNTRIES[place]
                require(code not in observed, 'Два юрлица для одной страны')
                observed[code] = dict(entity=entity, document_name=title)
    require(observed, 'Нет стран Trading 212')
    schemes = {}
    for title, div in panels(page(protection.identify('uk_212'))):
        entity = {'Trading 212 UK Ltd. Protection': 'TUK', 'Trading 212 Markets Ltd. Protection': 'TCY',
                  'Trading 212 EU Protection': 'TDE'}[title]
        pattern = (r'Investment Protection .{0,180}?eligible for (\w+) compensation of up to ([£€])([\d,]+)'
                   if entity == 'TUK' else r'\((\w+)\) (?:for )?up to ([£€])([\d,]+)')
        schema, symbol, limit = extract(pattern, text(div)).groups()
        require(entity not in schemes, 'Дублируется схема компенсации')
        schemes[entity] = dict(before=directory[entity]['scheme'], after=schema,
                               cap=int(limit.replace(',', '')), ccy={'£': 'GBP', '€': 'EUR'}[symbol])
    require(schemes.keys() == {'TUK','TCY','TDE'}, 'Неполный список схем')
    old = {c: v['t212'] for c, v in data('geography/countries').items() if 't212' in v}
    delta = {c: dict(before=old.get(c), after=observed.get(c)) for c in sorted(old.keys() | observed.keys())
             if c not in old or c not in observed or old[c] != observed[c]['entity']}
    tree = page(lightyear.identify('ly_coverage'))
    node = one((t for t in tree.xpath('//table') if 'Where personal accounts are available' in text(t)), 'Lightyear')
    names, exclusions = table(node)[1]
    places = [COUNTRIES[re.sub(r'^(?:and )?(?:the )?', '', n)] for n in names.rstrip('.').split(', ')]
    before = one((r for r in data('research/broker-access') if r['source'] == 'ly_coverage'), 'Lightyear')
    require('tax resident or citizen of the United States' in exclusions,
            'Изменились условия по гражданству или налоговому статусу США')
    providers = dict(re.findall(r'In (?:the )?(UK|Europe), the service is provided by ([^,]+),', text(tree)))
    require(providers.keys() == {'Europe','UK'}, 'Юрлица Lightyear не установлены')
    return dict(trading212=dict(residence=observed, differences=delta, investor_schemes=schemes,
                                citizenship=None, account_access=None),
                lightyear=dict(personal_residence=sorted(places), providers=providers,
                               added=sorted(set(places)-set(before['countries'])),
                               missing=sorted(set(before['countries'])-set(places)),
                               exclusions=exclusions, account_access=None))


def custody(args, tde, tuk, ib):
    tree = page(tde.identify('tde_custody'))
    article = text(one(tree.xpath('//article'), 'TDE'))
    require('applicable only to clients of Trading 212 EU GmbH' in article, 'Нет области TDE')
    custodians = dict((abbr, name) for name, abbr in re.findall(
        r'([A-Za-z ]+) \(([A-Z]+)\)', extract(r'two sub-custodians: ([^.]+)\.', article)[1].replace(' and ', ',')))
    routes = []
    for t in tree.xpath('//article//table'):
        rows = table(t)
        if not rows or rows[0] != ['Market / Instrument Type', 'Depository (CSD)', 'Country']:
            continue
        context = text(t.xpath('preceding::p[1]')[0])
        code = extract(r'^(\w+) (?:also )?acts as (?:a )?sub-custodian', context)[1]
        for market, csd, country in rows[1:]:
            require(market and csd and country, 'Неполная цепочка хранения')
            routes.append(dict(custodian=custodians[code], market=market, csd=csd, country=country))
    require(routes and {r['custodian'] for r in routes} == set(custodians.values()), 'Не все таблицы CSD найдены')
    records = extract(r'Trading 212 maintains records of [^.]+\.', article)[0]
    domicile = extract(r'Regardless of which exchange they trade on, these ETFs settle at [^.]+\.', article)[0]
    uk = text(one(page(tuk.identify('tukAssets')).xpath('//article'), 'TUK'))
    require('Trading 212 UK Ltd' in uk, 'Не найдено юрлицо TUK')
    names = extract(r'We work with ([^.]+) to help safeguard your assets', uk)[1].split(' and ')
    ireland = text(page(ib.identify('ibie')))
    affiliate = extract(r'Interactive Brokers Ireland Limited .{0,18}custodies certain of your securities positions '
                        r'with its US affiliate, ([A-Za-z ]+) \(', ireland)[1].strip()
    links = {'TDE': dict(custodians=sorted(custodians.values()), csds=routes, ie_lu=domicile, records=records),
             'TUK': dict(custodians=names, records=None, csds=None),
             'IBIE': dict(custodians=[affiliate], scope='certain positions', records=None, csds=None)}
    existing = data('accounts/directory')['overlaps']
    common = [dict(entities=['IBIE','TDE'], custodian=affiliate, scope='possible',
                   in_broker_overlaps=any(set(x) == {'IB','T212'} for x in existing))] if affiliate in custodians.values() else []
    return dict(links=links, common=common, instrument_custodian=None)

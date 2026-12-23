"""Одна и та же заявка до и после изменения отдельных частей тарифа."""
from decimal import Decimal, ROUND_HALF_UP
import re
import subprocess

from core import data, extract, norm, one, page, require, text

SOURCES = {'t212fx': 'costt212fx', 't212fees': 'costt212app', 'ibfees': 'costibeu'}
NUMBER = r'([0-9]+(?:[.,][0-9]+)?)'


def number(raw):
    require(re.fullmatch(NUMBER, raw), 'Ожидалось неотрицательное число')
    value = Decimal(raw.replace(',', '.'))
    require(value.is_finite() and value >= 0, 'Недопустимая сумма')
    return value


def pct(raw):
    rate = number(raw) / 100
    require(rate <= 1, 'Ставка выше 100%')
    return rate


def money(value):
    return float(Decimal(value).quantize(Decimal('.01'), rounding=ROUND_HALF_UP))


def playlist(body, amount):
    require(body.startswith(b'%PDF-'), 'Нужен оригинал PDF Bolero')
    result = subprocess.run(['pdftotext','-layout','-','-'], input=body, capture_output=True,
                            timeout=45, check=True)
    s = norm(result.stdout.decode('utf-8'))
    date = extract(r'Tarifs valables à partir de (\w+ \d{4})', s)[1]
    require('Pas de droits de garde' in s, 'Проверьте хранение Bolero')
    section = extract(r'Playlist ETF de Bolero .+?Tous les produits cotés en bourse', s)[0]
    start, fee = extract(r"Jusqu'à ([\d ]+) € " + NUMBER + r'\s*€', section).groups()
    bands = [(number(start.replace(' ','')), number(fee))]
    end = 0
    for match in re.finditer(r'([\d ]+,\d\d) € - ([\d ]+) € ' + NUMBER + r'\s*€(?!/)', section):
        lo, hi, fee = match.groups()
        end = match.end()
        require(number(lo.replace(' ','')) == bands[-1][0] + Decimal('.01'), 'Разрыв шкалы Bolero')
        bands.append((number(hi.replace(' ','')), number(fee)))
    require(len(bands) == 3, 'Проверьте шкалу Bolero')
    remainder = section[end:section.index('Tous les produits')].strip()
    return dict(scope='Bolero · Playlist ETF · EUR · ordre en ligne', effective_from=date,
                custody=0, bands=[dict(max_eur=float(n), fee_eur=float(f)) for n,f in bands],
                other_bands_for_review=remainder, changes=[], account_access=None,
                example=dict(amount=float(amount), ccy='EUR', before=None, delta=None,
                             after=next((float(f) for n,f in bands if amount <= n), None)))


def fee_page(body):
    tree = page(body)
    for node in tree.xpath('descendant-or-self::*[@style or @hidden or @aria-hidden or self::template]'):
        style = re.sub(r'/\*.*?\*/|\s+', '', node.get('style', '').lower(), flags=re.S)
        hidden = re.search(r'(?:^|;)(?:display:none|visibility:(?:hidden|collapse)|content-visibility:hidden|'
                           r'opacity:[+-]?(?:0+|0*\.0+)(?:e[+-]?\d+)?%?)(?:!important)?(?:;|$)', style)
        if node.tag == 'template' or hidden or 'hidden' in node.attrib or node.get('aria-hidden','').lower() == 'true':
            require(node is not tree, 'Скрытый документ тарифа')
            node.drop_tree()
    return tree


def tariff(args, source):
    key = args.adapter
    amount = number(args.amount or {'bolpdf':'1000','tdfees':'9000','ibfees':'2000'}.get(key, '97500'))
    require(amount > 0, 'Ожидалась положительная сумма')
    body = source.identify(SOURCES.get(key, key))
    if key == 'bolpdf':
        return playlist(body, amount)
    tree = fee_page(body)
    s = text(tree)
    extra = {}
    if key in ('t212fx', 't212fees'):
        broker, ccy = 'T212', 'PLN'
        scope = 'Trading 212 Invest · конвертация при покупке в иной валюте'
        require(len(tree.xpath('//article')) == 1, 'Нужна статья справочного центра')
        article = text(tree.xpath('//article')[0])
        if key == 't212fx':
            header = one(tree.xpath('//article//h1'), 'Заголовок Invest')
            require(text(header) == 'What is the FX fee? (Invest & Stocks ISA)', 'Не установлен вид счёта')
            paragraph = one((p for p in tree.xpath('//article//p') if 'When executing an order' in text(p)),
                            'Условие конвертации')
            raw = extract(r'^When executing an order with an instrument in a different currency, '
                          r'the value of the trade will be converted to the stock[’\x27]s currency using the '
                          r'spot exchange rate \+ ' + NUMBER + r'\s*% FX fee\.$', text(paragraph))[1]
            values = {'fx': pct(raw)}
        else:
            require('only fee Trading 212 can charge your Invest' in article, 'Изменился состав тарифа')
            raw = extract(r'FX fee\s*:\s*' + NUMBER + r'\s*% Trading commission: Free Custody Fee: Free', article)[1]
            values = {'fx': pct(raw), 'account': 0, 'trade': 0, 'custody': 0}
        extra.update(raw_percent=raw, same_currency=0, conversion='percent / 100')
        def cost(v):
            return amount * v['fx']
    elif key == 'ingx':
        broker, ccy = 'ING', 'EUR'
        scope = 'ING Direkt-Depot · Xetra · обычное поручение'
        flat, rate, cap = extract(r'Ordergebühr \(Orderprovision der ING\) ' + NUMBER +
                                  r' Euro \+ ' + NUMBER + r'% vom Kurswert, maximal ' + NUMBER + r' Euro', s).groups()
        venue = extract(r'Xetra, Frankfurt, Düsseldorf, Hamburg, Hannover ' + NUMBER + r' Euro', s)[1]
        values = {'trade.EUR.flat': number(flat), 'trade.EUR.pct': pct(rate),
                  'trade.EUR.cap': number(cap), 'trade.EUR.venueExtra': number(venue)}
        def cost(v):
            return min(v['trade.EUR.flat'] + amount * v['trade.EUR.pct'], v['trade.EUR.cap']) + v['trade.EUR.venueExtra']
    elif key == 'ibfees':
        broker, ccy = 'IB', 'EUR'
        scope = 'Interactive Brokers Ireland · Германия · Fixed SmartRouting · целые бумаги'
        require('Interactive Brokers Ireland' in s, 'Проверьте юрлицо IB')
        block = extract(r'Germany Monthly Trade Value \(EUR\).{0,95}Fixed - IB SmartRouting .{0,950}?'
                        r'Maximum per order \(shares\) EUR [\d.]+ None', s)[0]
        rate = extract(r'≤ [\d,]+ [\d.]+% of Trade Value ' + NUMBER + r'% of Trade Value', block)[1]
        minimum = extract(r'Minimum per order \(shares\) EUR [\d.]+ EUR ' + NUMBER, block)[1]
        values = {'trade.IE.pct': pct(rate), 'trade.IE.min.EUR': number(minimum)}
        extra['maximum'] = 'None'
        def cost(v):
            return max(amount * v['trade.IE.pct'], v['trade.IE.min.EUR'])
    elif key == 'hlfees':
        broker, ccy = 'HL', 'GBP'
        scope = 'HL Fund & Share Account · 0–19 сделок в прошлом месяце · одна покупка ETF и 12 месяцев хранения'
        require('Fund & Share Account' in s, 'Не установлен вид счёта HL')
        rate, cap = extract(r'Account charge for shares and other equities .{0,180}?Annual account charge\* Any '
                            + NUMBER + r'% \(capped at £' + NUMBER + r' per month\)', s).groups()
        trade = extract(r'0 - 19 trades last month £' + NUMBER, s)[1]
        values = {'trade.GBP.ETF': number(trade), 'custody.GBP.ETF.pct': pct(rate),
                  'custody.GBP.ETF.monthCap': number(cap)}
        def cost(v):
            return v['trade.GBP.ETF'] + 12 * min(v['custody.GBP.ETF.monthCap'], amount * v['custody.GBP.ETF.pct'] / 12)
    elif key == 'tdfees':
        broker, ccy = 'TD', 'CAD'
        scope = 'TD Direct Investing · 4 квартала после льготного срока · нет пополнений или иных льгот'
        require('TD Direct Investing' in s and 'Household Program' in s, 'Не подтверждены условия TD')
        threshold, quarterly = extract(r'Account maintenance fees For accounts with a total balance less than '
                                       r'\$([\d,]+), you will be charged \$(\d+) quarterly maintenance fees', s).groups()
        deposit = extract(r'pre-authorized contribution of at least \$(\d+) a month', s)[1]
        require('introductory six months' in s, 'Изменился льготный срок TD')
        values = {'account.CAD.quarterly': number(quarterly), 'account.CAD.belowBalance': number(threshold.replace(',','')),
                  'account.CAD.waivedIfMonthlyPreauthorizedAtLeast': number(deposit), 'account.CAD.waivedIntroMonths': 6}
        def cost(v):
            return 4 * v['account.CAD.quarterly'] if amount < v['account.CAD.belowBalance'] else 0
    book = data('portfolios/fees')
    before, changes = {}, []
    for field, value in values.items():
        path = f'brokers.{broker}.{field}'
        old = book
        for part in path.split('.'):
            old = old[part]
        before[field] = Decimal(str(old))
        if before[field] != value:
            changes.append(dict(path=path, before=old, after=float(value)))
    previous, current = cost(before), cost(values)
    return dict(scope=scope, baseline=book['date'], changes=changes, broker=broker,
                fields={f'brokers.{broker}.{k}': float(v) for k,v in values.items()}, **extra,
                example=dict(amount=float(amount), ccy=ccy, before=money(previous),
                             after=money(current), delta=money(current-previous)))

"""Локальные синтетические документы. Запуск из любого каталога без сети."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[2]
VWCE = 'IE00BK5BQT80'
EXS1 = 'DE0005933931'


class Evidence(unittest.TestCase):
    def run_import(self, adapter, *docs, args=(), fails=False, previous=None):
        with tempfile.TemporaryDirectory() as work:
            files = [Path(work, str(i)) for i in range(len(docs))]
            for path, body in zip(files, docs):
                if isinstance(body, dict):
                    with zipfile.ZipFile(path, 'w') as archive:
                        for name, xml in body.items():
                            archive.writestr(name, xml)
                else:
                    path.write_text(body, encoding='utf-8')
            if previous:
                report = Path(work, 'previous.json')
                report.write_text(json.dumps(previous), encoding='utf-8')
                args = [*args, '--previous', str(report)]
            result = subprocess.run([sys.executable, '-B', str(ROOT/'scripts/evidence'), adapter,
                                     *files, '--checked', '2026-12-23', *args], cwd=work,
                                    capture_output=True, text=True)
            if fails:
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertFalse(result.stdout)
                return
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(len(report['documents']), len(docs))
            self.assertTrue(all(d['url'].startswith('https://') and len(d['sha256']) == 64
                                for d in report['documents']))
            return report

    def test_bolero_class_currency_is_not_a_quote(self):
        doc = f'<table><tr><th>Nom</th><th>Code ISIN</th></tr><tr><td>Model USD ACC (NEW)</td><td>{VWCE}</td></tr></table>'
        report = self.run_import('bolcat', doc)
        row = next(r for r in report['matches'] if r['site_id'] == 'VWCE')
        self.assertEqual((row['broker_symbol'], row['broker_ccy'], row['broker_venue'], row['match']),
                         ('NEW', None, None, 'playlist'))
        self.assertIn('broker_symbol', report['changed'][VWCE])
        missing = self.run_import('bolcat', doc.replace(' (NEW)', ''))
        self.assertIsNone(missing['matches'][0]['broker_symbol'])
        currency = self.run_import('bolcat', doc.replace('(NEW)', '(USD)'), previous=report)
        self.assertIsNone(currency['matches'][0]['broker_symbol'])
        self.run_import('bolcat', doc.replace(VWCE, VWCE[:-1] + '1'), fails=True)

    # R159. Один изменившийся заголовок среди нескольких таблиц не должен скрыть часть Playlist.
    def test_bolero_incomplete_table(self):
        def section(label, code):
            return f'<table><tr><th>Nom</th><th>{label}</th></tr><tr><td>Model (FUND)</td><td>{code}</td></tr></table>'
        self.run_import('bolcat', section('ISIN', VWCE) + section('Code ISIN', EXS1), fails=True)

    def test_trading_listing_and_exclusions(self):
        product = dict(ticker='VWCEd_EQ', isin=VWCE, shortName='VWCE', currency='EUR', exchangeId=7,
                       type='ETF', dealerExclusions=['T212AU'], isaIneligible=True)
        def run():
            return self.run_import('trading', json.dumps(dict(instruments=[product], workingSchedules=[
                dict(id=7, readableCaption='Deutsche Börse Xetra', countryCode='DE')])))['matches']
        rows = run()
        self.assertEqual([r['site_id'] for r in rows if r['match'] == 'exact_listing'], ['VWCE'])
        self.assertEqual(rows[0]['dealer_exclusions'], 'T212AU')
        self.assertTrue(rows[0]['isaIneligible'])
        del product['currency'], product['dealerExclusions']
        self.assertTrue(all(r['match'] == 'isin_only' and r['dealer_exclusions'] is None for r in run()))

    def test_discovery_only_new_etf_classes(self):
        new = 'ZZ0000000008'
        rows = [dict(ticker=k, isin=new, type=t, subclasses=classes, fullName='Test Fund',
                     currency='USD', shortName='TEST', exchangeId=7) for k,t,classes in [
                         ('fund','ETF',['EQUITY_FUNDS']), ('share','STOCK',[]),
                         ('etc','ETF',['EXCHANGE_TRADED_COMMODITY']), ('leveraged','ETF',['LEVERAGED_FUND'])]]
        result = self.run_import('trading', json.dumps(dict(instruments=rows, workingSchedules=[
            dict(id=7, readableCaption='Test Venue', countryCode='US')])))
        candidate, = result['discovery']
        self.assertEqual((candidate['name'],candidate['isin'],candidate['product_id']), ('Test Fund',new,'fund'))
        self.assertEqual(result['matches'],[])
        doc = f'<table><tr><th>Nom</th><th>Code ISIN</th></tr><tr><td>Model ETF USD (ABC)</td><td>{new}</td></tr></table>'
        candidate, = self.run_import('bolcat',doc)['discovery']
        self.assertIsNone(candidate['broker_ccy'])
        self.assertEqual(candidate['type'],'ETF')
        self.assertEqual(self.run_import('bolcat',doc.replace(new,VWCE))['discovery'],[])

    def test_trading_missing_restriction_is_unknown(self):
        def sample(limit):
            return json.dumps(dict(instruments=[dict(ticker='X',isin=VWCE, **limit)],
                                   workingSchedules=[]))
        old = self.run_import('trading',sample(dict(isaIneligible=False, dealerExclusions=[])))
        new = self.run_import('trading',sample({}),previous=old)
        self.assertEqual(set(new['changed']['X']), {'isaIneligible','dealer_exclusions'})

    def test_access_does_not_grant_an_account(self):
        def panel(key, body):
            return f'<h3>{key}</h3><div class="panel">{body}</div>'
        residence = '<article>country of residence' + panel('Trading 212 Markets Ltd.',
                     '<table><tr><td>Poland</td></tr></table>') + '</article>'
        uk = panel('Trading 212 UK Ltd. Protection',
                   'Deposit £120,000 Investment Protection If eligible for FSCS compensation of up to £85,000')
        schemes = '<article>'+uk+panel('Trading 212 Markets Ltd. Protection', '(ICF) for up to €20,000') + panel('Trading 212 EU Protection','(EdW) up to €20,000') + '</article>'
        ly = ('<table><tr><th>Where personal accounts are available</th></tr>'
              '<tr><td>Belgium, and the United Kingdom.</td><td>If you are a tax resident or citizen of the United States.</td></tr></table>'
              'In the UK, the service is provided by Lightyear UK Ltd, in the UK. In Europe, the service is provided by Lightyear Europe AS, in the EU.')
        r = self.run_import('access', residence, schemes, ly)
        self.assertIsNone(r['trading212']['account_access'])
        self.assertEqual(r['trading212']['investor_schemes']['TUK']['cap'],85000)
        self.assertIn('United States',r['lightyear']['exclusions'])
        self.run_import('access', residence, schemes, ly.replace('citizen','resident'),fails=True)

    def test_custody_is_partial(self):
        tde = ('<article>applicable only to clients of Trading 212 EU GmbH. two sub-custodians: '
               'Interactive Brokers LLC (IBKR) and Custody Ltd (BNY). '
               'Trading 212 maintains records of each client. Regardless of which exchange they trade on, these ETFs settle at X.')
        for name in ['IBKR','BNY']:
            tde += (f'<p>{name} acts as a sub-custodian</p><table>'
                    '<tr><th>Market / Instrument Type</th><th>Depository (CSD)</th><th>Country</th></tr>'
                    '<tr><td>ETF</td><td>CSD</td><td>Market</td></tr></table>')
        tuk = '<article>Trading 212 UK Ltd. We work with A and B to help safeguard your assets.</article>'
        ib = 'Interactive Brokers Ireland Limited (IBIE) custodies certain of your securities positions with its US affiliate, Interactive Brokers LLC (IBLLC)'
        r = self.run_import('custody', tde+'</article>', tuk, ib)
        self.assertEqual(r['common'][0]['scope'],'possible')
        self.assertIsNone(r['instrument_custodian'])
        self.assertIsNone(r['links']['TUK']['csds'])

    def test_invest_fee_and_controls(self):
        text = ('<article><h1>What is the FX fee? (Invest &amp; Stocks ISA)</h1>'
                '<p>When executing an order with an instrument in a different currency, '
                'the value of the trade will be converted to the stock’s currency using the '
                'spot exchange rate + 0,20% FX fee.</p> Example 2%</article>')
        report = self.run_import('t212fx', text)
        self.assertEqual(report['changes'], [dict(path='brokers.T212.fx', before=.0015, after=.002)])
        self.assertEqual(report['example']['delta'], 48.75)
        self.assertEqual(report['same_currency'], 0)
        self.run_import('t212fx', text, args=['--amount','bad'], fails=True)
        self.run_import('t212fx', text.replace('0,20%', ''), fails=True)
        self.run_import('t212fx', text.replace('Invest', 'CFD'), fails=True)
        self.run_import('t212fx', text.replace('0,20%', '0,20% FX fee. spot exchange rate + 1%'), fails=True)

    # R160. Условие операции и сама ставка должны находиться в одном видимом абзаце.
    def test_fx_hidden_or_changed_operation(self):
        doc = ('<article><h1>What is the FX fee? (Invest &amp; Stocks ISA)</h1>'
               '<p>When executing an order with an instrument in a different currency, '
               'the value of the trade will be converted to the stock’s currency using the '
               'spot exchange rate <strong>+ 0.15% FX fee.</strong></p></article>')
        for changed in [doc.replace('<p>', '<p hidden>'),
                        doc.replace('<p>', '<p style="opacity: 0 !important">'),
                        doc.replace('<p>', '<p style="opacity: 0.0">'),
                        doc.replace('<p>', '<p aria-hidden="true">'),
                        doc.replace('<strong>', '<strong style="display: none">'),
                        doc.replace('in a different currency', 'in the same currency')]:
            with self.subTest(changed=changed):
                self.run_import('t212fx', changed, fails=True)

    # R160. Общий фильтр скрытых фрагментов распространяется и на другие тарифы.
    def test_hidden_fees(self):
        app = ('<article><p hidden>only fee Trading 212 can charge your Invest FX fee: '
               '0.20% Trading commission: Free Custody Fee: Free</p></article>')
        with self.subTest(adapter='t212fees'):
            self.run_import('t212fees',app,fails=True)
        for key, text in [
            ('ingx','Ordergebühr (Orderprovision der ING) 4,90 Euro + 0,25% vom Kurswert, maximal 60,00 Euro Xetra, Frankfurt, Düsseldorf, Hamburg, Hannover 2,90 Euro'),
            ('hlfees','Fund & Share Account Account charge for shares and other equities Including Exchange Traded Funds (ETFs). Annual account charge* Any 0.35% (capped at £11 per month) 0 - 19 trades last month £6.95'),
            ('tdfees','TD Direct Investing Account maintenance fees For accounts with a total balance less than $15,000, you will be charged $30 quarterly maintenance fees. Household Program pre-authorized contribution of at least $100 a month. introductory six months'),
            ('ibfees','Interactive Brokers Ireland Germany Monthly Trade Value (EUR) Tiered Fixed - IB SmartRouting SM Fixed - Direct Routing ≤ 50,000,000 0.05% of Trade Value 0.08% of Trade Value Minimum per order (shares) EUR 1.25 EUR 4.00 Maximum per order (shares) EUR 29.00 None')]:
            with self.subTest(adapter=key):
                self.run_import(key, '<section style="opacity: .00 !important">' + text + '</section>', fails=True)

    def test_commission_minimum_cap_and_billing(self):
        ib = 'Interactive Brokers Ireland Germany Monthly Trade Value (EUR) Tiered Fixed - IB SmartRouting SM Fixed - Direct Routing ≤ 50,000,000 0.05% of Trade Value 0.08% of Trade Value Minimum per order (shares) EUR 1.25 EUR 4.00 Maximum per order (shares) EUR 29.00 None'
        self.assertEqual(self.run_import('ibfees', ib, args=['--amount','200'])['example']['after'], 4)
        ing = 'Ordergebühr (Orderprovision der ING) 4,90 Euro + 0,25% vom Kurswert, maximal 60,00 Euro Im Direkt-Depot Young: nur 1,90 Euro Xetra, Frankfurt, Düsseldorf, Hamburg, Hannover 2,90 Euro'
        self.assertEqual(self.run_import('ingx', ing)['example']['after'], 62.90)
        hl = 'Fund & Share Account Account charge for shares and other equities Including Exchange Traded Funds (ETFs). Annual account charge* Any 0.35% (capped at £11 per month) 0 - 19 trades last month £6.95'
        self.assertEqual(self.run_import('hlfees', hl)['example']['after'], 138.95)
        td = 'TD Direct Investing Account maintenance fees For accounts with a total balance less than $15,000, you will be charged $30 quarterly maintenance fees. Household Program pre-authorized contribution of at least $100 a month. introductory six months'
        self.assertEqual(self.run_import('tdfees', td, args=['--amount','9000'])['example']['delta'], 20)

    def test_district_unique_offers(self):
        def ad(i, value, location='Nicosia', title='Flat for sale'):
            return json.dumps(dict(id=i, title=title, location=location, price_without_currency=value,
                                   currency='EUR', features=[{'text':'50 m²'}]), ensure_ascii=False)
        doc = ','.join([ad(i, 50000*i) for i in range(1,6)] + [ad(1, 50000), ad(6,0),
                         ad(7, 10, 'Limassol'), ad(8, 100000, title='Flat for rent')])
        r = self.run_import('offers', doc, args=['--district','Nicosia'])
        self.assertEqual((r['sample'], r['median_m2'], r['kind']), (5, 3000, 'offer'))
        self.run_import('offers', ad(1, 100), args=['--district','Nicosia'], fails=True)

    def test_sales_one_flat_per_transaction(self):
        csv = 'id_mutation,date_mutation,nature_mutation,valeur_fonciere,code_commune,nom_commune,code_departement,type_local,surface_reelle_bati\n'
        csv += ''.join(f'{i},2025-01-03,Vente,{v},01004,Town,01,{kind},40\n' for i,v,kind in [
            ('A',80000,'Appartement'), ('B',30000,'Maison'),('C',190000,'Appartement'),
            ('C',190000,'Dépendance'), ('D',120000,'Appartement')])
        r = self.run_import('dvf', csv, args=['--year','2025'])
        self.assertEqual((r['sample'], r['median_m2'], r['kind']), (2, 2500, 'sale'))
        current = self.run_import('dvf', csv.replace('120000','160000'), args=['--year','2025'],previous=r)
        self.assertEqual(current['difference_m2'],500)
        self.run_import('dvf', csv.replace('01004','02004'),args=['--year','2025'],previous=r,fails=True)

    def test_mortgage_key_and_period(self):
        csv = 'KEY,TIME_PERIOD,OBS_VALUE\nMIR.M.DE.B.A2C.A.R.A.2250.EUR.N,2026-11,4.35\nMIR.M.DE.B.A2C.A.R.A.2250.USD.N,2026-11,3.8'
        row, = self.run_import('mir_ecb', csv, args=['--period','2026-11'])['observations']
        self.assertEqual((row['country'],row['before'],row['after']),('DE',json.loads((ROOT/'data/housing/rates.json').read_text())['ECB']['markets']['DE'][1],4.35))
        self.run_import('mir_ecb', csv, args=['--period','2025-11'], fails=True)
        self.run_import('mir_ecb', csv + '\n' + csv.splitlines()[1], args=['--period','2026-11'], fails=True)

    def test_holdings_partial_coverage_and_dates(self):
        def top(name, day, value):
            head = f'<title>FTSE {name} Index ETF | Vanguard Canada</title><div>Top 10 Holdings As at {day}<table><tr><th>Holding name</th><th>% of market value</th></tr>'
            return head + ''.join(f'<tr><td>Share {i}</td><td>{value}%</td></tr>' for i in range(10)) + '</table></div>'
        one, two = top('Canada All Cap','Nov 30 2026',3), top('Global All Cap ex Canada','Nov 30 2026',1)
        result = self.run_import('holdings', one,two)
        self.assertEqual(result['overlap']['lower_bound_pct'],10)
        self.assertEqual(result['portfolios'][0]['sum_pct'],30)
        mixed = self.run_import('holdings', one, two.replace('Nov 30','Nov 29'))
        self.assertIsNone(mixed['overlap']['lower_bound_pct'])

    def test_daily_cash_and_bonds_without_asset_class(self):
        doc = ('Betashares Portfolio Holdings,\nFund ASX Code,OZBD\nDate,2026-12-21\n'
               'Ticker,Name,Issuer,Maturity Date,Coupon (%),Weight (%)\n'
               'A,Bond,Co,2030-12-31,1,16.75\nB,Bond,Co,2031-02-01,2,\n')
        p, = self.run_import('holdings', doc)['portfolios']
        self.assertEqual((p['rows'],p['sum_pct'],p['missing_weights']),(2,16.75,1))
        self.assertIsNone(p['positions'][1]['weight_pct'])

    def test_url_for_new_release_and_price_series(self):
        old = 'https://example.org/previous'
        current = 'https://example.org/newrelease'
        doc = ('<table><tr><th>Nom</th><th>Code ISIN</th></tr><tr><td>Model (NEW)</td><td>'
               + VWCE + '</td></tr></table>')
        report = self.run_import('bolcat',doc,args=['--url',old])
        result = self.run_import('bolcat',doc,args=['--url',current],previous=report)
        self.assertEqual(result['documents'][0]['url'],current)
        self.assertFalse(result['documents'][0]['same_bytes'])
        self.run_import('bolcat',doc,args=['--url','http://example.org'],fails=True)

    def test_credit_conditions_are_separate(self):
        law = ('Eesti Pank LTV ratio may not exceed 85%. with a state guarantee can be up to 90%. '
               'DSTI ratio may not exceed 50%. or an annual rate of 6%, whichever is higher. '
               'maximum permitted maturity of a housing loan contract is 30 years. '
               'up to 15% of the amount of housing loans issued')
        bank = 'SEB Home loan Self-financing from 20% or an additional collateral. Loan repayment term up to 30 years'
        r = self.run_import('credit', law, bank)
        self.assertEqual((r['bank']['down'],r['model']['down'],r['regulator']['ltv']),(20,15,85))
        self.assertEqual(r['bank_differences'],['down'])

    def test_exception_changes_are_scoped_to_one_article(self):
        body = '<title>Consolidated TEXT: 32014R0833 — EN — 27.11.2026</title>'
        for label in ('5b','5e','5f'):
            body += (f'<div id="art_{label}"><div>Operation {label} shall be prohibited.</div>'
                     f'<div>Rule {label} shall not apply to A.</div></div>')
        a = self.run_import('ruact',body)
        b = self.run_import('ruact',body.replace('5e shall not apply to A','5e shall not apply to B'), previous=a)
        self.assertEqual([r['article'] for r in b['rules'] if r['changed']], ['833/2014 · 5e'])
        self.assertIsNone(b['account_access'])
        self.run_import('ruact',body.replace('5e shall not apply','5e changed'),fails=True)

    def test_dk_exact_sheet_and_isin(self):
        book = {'xl/workbook.xml':'<workbook xmlns:r="urn:id"><sheets><sheet name="2026" r:id="rId3"/></sheets></workbook>',
                'xl/_rels/workbook.xml.rels':'<Relationships><Relationship Id="rId3" Target="worksheets/sheet7.xml"/></Relationships>',
                'xl/worksheets/sheet7.xml':f'<root><row><c r="B1"><v>ISIN-kode/-Code</v></c></row><row><c r="B2"><v>{VWCE}</v></c></row></root>'}
        s = self.run_import('dklist', book, args=['--year','2026','--isin',VWCE,'--isin',EXS1])
        self.assertEqual([r['status'] for r in s['classes']], ['listed','not_found'])
        self.run_import('dklist', book, args=['--year','2027'], fails=True)

    def test_hmrc_historical_only(self):
        def xml(cells):
            return '<table-row>' + ''.join(f'<cell>{x}</cell>' for x in cells) + '</table-row>'
        doc = dict([('content.xml','<table>' + xml(['']*5+['ISIN No','','Reporting Fund, with effect from','Ceased to be an RF on'])
                    +xml(['']*5+[VWCE,'','01/01/2020','31/01/2021'])+'</table>')])
        r = self.run_import('ukmaster', doc, args=['--year','2026','--isin',VWCE])
        self.assertEqual(r['classes'][0]['status'], 'outside_period')


if __name__ == '__main__':
    unittest.main()

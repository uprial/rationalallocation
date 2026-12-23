"""Cross-check named IBKR destinations with the application list, terms and contracts."""
import hashlib
import json
from urllib.parse import urlparse
from lxml import html

REGISTRY_DOCS = {
 'lrBank':['Wire Transfers','IB Liberia','any account in the world'],
 'lrTransfer':['Liberian and U.S. dollars being legal tender','individual making a foreign transfer of funds','no less than three banking days prior to the transfer'],
 'proofCH':['Authorised banks and securities firms','UBS Switzerland AG Zürich Bank 1'],
 'proofPL':['Powszechna Kasa Oszczędności Bank Polski SA','PKO BP oraz Inteligo'],
 'proofKH':['Canadia Bank Plc'],
 'proofCA':['TD Canada Trust is a trade name used by The Toronto-Dominion Bank'],
 'proofAU':['Commonwealth Bank of Australia'],
 'proofNZ':['Kiwibank Limited','29 November 2001'],
 'proofRS':['Raiffeisen banka a.d. Beograd','Списак банака'],
 'proofAE':['Abu Dhabi Commercial Bank','Head Office: Abu Dhabi'],
 'proofGB':['Lloyds Bank PLC','119278','H7FNTJ4851HG0EXQ1Z70'],
 'proofUS':['JPMorgan Chase Bank, National Association','"CERT":628','"ACTIVE":1'],
 'proofECB':['Cut-off date for changes in group structures: 1 November 2026',
  '851WYGNLUQLFZBSYGB56 CI COMMERZBANK Aktiengesellschaft','3KXUNHVVQFIJN6RHLO76 CI ING-DiBa AG',
  '549300GH3DFCXVNBHE59 CI „Swedbank”, AB','213800JD2L89GGG7LF07 CI Luminor Bank AS',
  'PQ0RAP85KK9Z75ONZW93 CI Bank of Cyprus Public Company Ltd','Q2GQA2KF6XJ24W42G291 CI The Governor and Company of the Bank of Ireland',
  '5493006QMFDDMYWIAM13 CI Banco Santander, S.A.','R0MUWSFPU8MPRO8K5P83 CI BNP Paribas S.A.',
  '529900GYIFZ0EH50GF42 CI Banco ActivoBank, S.A.','BFXS5XCH7N0Y05NIXW11 CI ABN AMRO Bank N.V.'],
 'ltLuminor':['Luminor Bank AS Lithuanian branch','Tallinn, Estonia'],
 'khLaw':['CS/RKM/0897/03','Article 16','Investment made abroad by resident','USD 100,000','prior declaration to the Central Bank','authorized intermediaries'],
 'khTransfer':['International Outward Remittance','Canadia Bank','The available currencies are: USD'],
 'kiBank':['ANZ Kiribati','overseas for personal or business reasons','Telegraphic Transfer Application Form'],
 'kiForm':['ANZ Bank (Kiribati) Limited','Purpose of payment (mandatory)','Beneficiary'],
 'uaControl':['НАЦІОНАЛЬНОГО БАНКУ УКРАЇНИ','24.02.2022 № 18',
  '14. Уповноваженим установам забороняється здійснювати транскордонний переказ валютних цінностей з України',
  '8) розрахунків за кордоном/переказів за кордон з рахунків клієнта банку',
  'за винятком розрахунків, що здійснюються з використанням коду категорії торговця 6211'],
 'sbPolicy':['Portfolio investment overseas by permanent residents of Solomon Islands is not permitted','DEALINGS IN FOREIGN SECURITIES'],
 'sbControl':['except with the authority of the Central Bank, acquires, disposes of','or otherwise deals with any foreign securities'],
 'nuBank':['13/11/2023','Banking arrangements extended for another five years','transactional banking services to all residents of Niue'],
 'nuTransfer':['US (international money transfers only)','ABA or FedWire','International services'],
 'nuStatus':['Niue is a self-governing state','all Niueans are New Zealand citizens'],
 'naTransfer':['BON 2026/01','Section B.7(A)(i)','overall limit of N$2 million per individual per calendar year','including investment purposes'],
 'naTax':['BON 2026/04','N$10 million per calendar year per private individual','Tax Clearance for Foreign Investment from NAMRA'],
 'waemuRules':['Entrée en vigueur','Dakar, le 7 juillet 2025'],
 'waemuMembers':['Bénin','Burkina','Côte d’Ivoire','Guinée-Bissau','Mali','Niger','Sénégal','Togo'],
 **{'hpay'+c:['Airtm','0.65%','USD 2.99']+(['USD 100,000'] if c in ('PA','PY') else [])
    for c in ('BR','CR','GT','HN','PA','PY','SV','UY')},
 'kwBanks':['National Bank of Kuwait','Conventional'],
 'omBanks':['Bank Muscat Website','BMUS OM RX'],
 'uzBanks':['Ipak Yuli','Joint-Stock Innovation Commercial Bank'],
 'mdDeposits':['a member institution of the Bank Deposits Coverage Fund','MOLDOVA — AGROINDBANK'],
 'moRules':['Article 109','No foreign exchange control policies','free flow of capital within, into and out of the Region'],
 'cnControl':['不得用于境外买房、证券投资'],
 'fjControl':['EXCHANGE CONTROL POLICY EFFECTIVE FROM 1 JANUARY 2026','Offshore Investment','Individuals and business Suspended','held offshore, opening an offshore bank account'],
 'bzControl':['specific permission of the Central Bank is required for all outward investments','Sections 15 and 28','case-by-case basis'],
 'bbControl':['Residents seeking to make investments abroad require the permission of the Central Bank of Barbados','FOREIGN CURRENCY SECURITIES'],
 'wsControl':['Offshore Investments are subject to Exchange Control regulations and requires CBS approval','Individuals and Business Entities'],
 'ibukterm':['IBUK and IBLLC Client Agreement','Under these Terms, IBLLC provides custody services to you','SIPC does not cover fluctuations'],
 'ibukguide':['Principal Trading Account','IBLLC is the carrying broker','trade execution and custody'],
 'ibuk':['To the extent that your securities and cash are custodied at IBLLC, they are protected by SIPC'],
 'ibukfee':['USD 0.0035 USD 0.005','USD 1.00','1% of Trade Value'],
 'ibch1':['Clients residing in Switzerland open their accounts with Interactive Brokers (U.K.) Limited'],
 'ibdifc':['Introducing you to IBUK and IBLLC','for IBLLC to hold your money and/or assets in custody'],
 'ibdubinfo':['IBUK DIFC Branch services clients','F008423','Arranging Custody'],
 'euOct':['OCTs are neither part of the EU territory nor of the EU single market','Greenland','Aruba','Bonaire','Sint Maarten','Curaçao'],
 'linkQAR':['pegged against the US Dollar at QAR 3.64'],
 'linkBHD':['fixed exchange rate regime between the Bahraini dinar and the US dollar'],
 'linkOMR':['fixed peg of the RO to the US Dollar'],
 'linkGIP':['Pounds sterling is the currency in Gibraltar'],
 'linkSAR':['fixed by SAMA at 3.75 Saudi riyals per U.S. dollar'],
 'chFunds':['Vanguard FTSE All-World UCITS ETF Vanguard Funds PLC F00188470',
            'Vanguard Global Aggregate Bond Vanguard Funds PLC F01296699',
            'iShares $ Treasury Bond 1-3yr UCITS iShares Public Limited Company F00144273'],
 'chibtcde':['Basisinformationsblatt','IE00BK7XZ629','Hedged CHF'],
 'chvagxde':['Basisinformationsblatt','IE00BG47KF31'],
 'chvwrade':['Basisinformationsblatt','IE00BK5BQT80'],
 'hfin':['CRD# 311868','SEC# 8-70646','APEX CLEARING CORPORATION','FULLY DISCLOSED BASIS'],
 'hcrs':['$0.10 for whole shares','during regular market hours','no account minimum requirements'],
 'hagr':['unsolicited accounts from non-U.S. residents','W-8BEN','18 years old or older'],
 'hfee':['Regular users','whole shares $0.10 per trade','$4.99 per month','60+ days'],
 'hpayPE':['Cross Payments','0.45%','USD 2.99'],
 'hpayAR':['Depósito de banco','0.55%','USD 2.99'],
 'hpayCL':['Khipu','0.55%','USD 2.99'],
 'hpayDO':['Momento','DOP 0.90%','USD 1.99'],
 'hpayCO':['PSE','0.45%','USD 1.99','USD 30,000'],
 'hpayMX':['SPEI','0.45%','USD 2.99','USD 25,000'],
 'hpayEC':['1.50%','ISD 5%','USD 1.99','USD 1,000 con Banco Pichincha','USD 10,000 con Banco Guayaquil'],
 'hfund':['only from your personal bank account'],
 'hpassport':['ID or passport'],
 'hblocked':['Haiti','Venezuela','Nicaragua','Bolivia','Guyana','Cuba'],
 'tukIdentity':['Firm Name: Trading 212 UK Limited','Firm Reference Number: 609146'],
 'tukCompany':['TRADING 212 UK LIMITED','08590005','Active'],
 'tukTerms':['FCA register number is 609146','as a Retail Client','not to offer accounts to US persons','FATCA'],
 'tukAssets':['The Bank of New York Mellon and Interactive Brokers','FSCS protects you up to £85,000'],
 'fcaCustody':['regardless of the location of the client','wherever they live or move to'],
 'frOuter':['Article 349','French Guiana','Guadeloupe','Martinique','Mayotte','Réunion'],
 'tdeTerms':['BaFin ID number 10109603','not to offer accounts to US Persons','EdW'],
 'costt212app':['0.15%','Trading commission','Custody Fee'],
 'ibroute':['Choose Your Country or Region'],
 'ibentity':['country of legal residency'],
 'ibaccept':['citizens and residents of most countries','Office of Foreign Assets Control','higher risk'],
 'ibexch':['Clients from most countries can trade Exchange Traded Funds','Stocks permissions'],
 'ibllcterm':['Interactive Brokers LLC Client Agreement','FINRA and SIPC Member','CRD#: 36418'],
 'ibpriip':['European Economic Area (EEA)','United Kingdom (UK)','block trading in a PRIIP if a KID is not available'],
 'iboverseas1':['cash account under IBLLC US','stocks, bonds, mutual funds and ETFs'],
 'ibinoverseas':['cash-type account opened with IBLLC'],
 'ibcoinover':['Indian Residents (Trading Overseas Only)','PAN Card','cash accounts only']
}

def extract_country_directory(raw, names, urls):
    def tree(k):
        return html.fromstring(raw[k], parser=html.HTMLParser(encoding='UTF-8'))
    tags = tree('ibentity').xpath('//script[@type="application/ld+json"]')
    faq, = [f for f in (json.loads(n.text) for n in tags) if f.get('@type')=='FAQPage']
    item = faq['mainEntity']
    if isinstance(item, list):
        item, = item
    answer = html.fragment_fromstring(item['acceptedAnswer']['text'], create_parent=True)
    links = set(answer.xpath('.//a/@href'))
    text = ' '.join(' '.join(answer.itertext()).split())
    assert {urls['ib'], urls['ibroute']} <= links
    assert "based upon the account holder's country of legal residency" in text
    assert "use Choose Your Country or Region to be directed automatically to the correct IBKR entity's webpage" in text
    accepted = tree('ib').xpath('//main//section//div[@class="col-12 col-md-4"]/p')
    labels = {p.text_content().strip():p.xpath('string(./text()[1])').strip() for p in accepted}
    assert len(labels)==len(accepted)==len(names) and set(labels)==set(names.values())
    directory = tree('ibroute')
    footer = directory.xpath('//p[@class="entity-name"]/a')
    firms = {urlparse(p.get('href')).hostname:p.text_content().strip() for p in footer}
    assert len(footer)==len(firms)==9
    for host, name in {
        'www.interactivebrokers.com':'Interactive Brokers LLC',
        'www.interactivebrokers.co.uk':'Interactive Brokers (U.K.) Limited',
        'www.interactivebrokers.ie':'Interactive Brokers Ireland Limited',
    }.items():
        assert firms[host]==name and name in text
    rows = directory.xpath('//main//section//p/a[@target="_self"]')
    destinations = {e.text_content().strip():e.get('href') for e in rows}
    assert len(destinations)==len(rows)
    assert set(destinations.values())=={'https://'+host for host in firms}
    joined = {c:labels[label] for c,label in names.items()}
    assert joined['AQ']=='Antarctica' and 'Antartica' in destinations
    joined['AQ']='Antartica'
    assert set(joined.values()) < set(destinations)
    assert set(destinations)-set(joined.values())=={'Venezuela'}
    return {c:firms[urlparse(destinations[label]).hostname] for c,label in joined.items()}


def verify_routes(raw, names, urls, fixture, check):
    # R124. Annex 3, pp. 8–9, is a scan. A text match on the document title
    # cannot prove the 75% rule. Inspect the pages again if this file changes.
    assert hashlib.sha256(raw['waemuRules']).hexdigest()=='5134f72459c60f312be6a3c6c0e054e1ae23076f8c8188b94f5af0e74a447d73'
    firms = extract_country_directory(raw, names, urls)
    assert set(fixture['ibLLC']).isdisjoint(fixture['ibIndia'])
    assert 'VE' not in firms and 'BY' not in firms
    for iso in fixture['ibLLC']:
        assert firms[iso]=='Interactive Brokers LLC', (iso, firms[iso])
    for iso in fixture['ibPrincipal']:
        assert firms[iso]=='Interactive Brokers (U.K.) Limited', (iso, firms[iso])
    # Dubai is a separate introducer. The selector alone gives an incomplete picture.
    assert fixture['ibDubai']==['AE'] and firms['AE']=='Interactive Brokers LLC'
    # The overseas cash account is an explicit exception to local onboarding.
    assert fixture['ibIndia']==['IN'] and 'India' in firms['IN']
    check('ibfee',['IBKR Pro - Fixed','USD 0.005','USD 1.00','1% of Trade Value','US Residents Only'])
    for k,terms in REGISTRY_DOCS.items():
        check(k,terms)
    return firms

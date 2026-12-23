import copy
from datetime import date, timedelta
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'scripts'))
import freshness as f

TODAY=date(2027,2,1)


class Publication(unittest.TestCase):
    def setUp(self):
        self.meta=f.read(f.META)

    def test_inventory(self):
        f.inventory(self.meta)
        self.meta['evidence']['sources.json']['blob']='not-reviewed'
        with self.assertRaises(ValueError):
            f.inventory(self.meta)

    def test_review(self):
        old=copy.deepcopy(self.meta)
        name='broker-access.json'
        self.meta['evidence'][name]['blob']='new'
        with self.assertRaises(ValueError):
            f.transition(old,self.meta,set())
        self.meta['changes'].append(dict(file=name,input='new',status='applied',target='accounts/directory.json'))
        with self.assertRaises(ValueError):
            f.transition(old,self.meta,set())
        f.transition(old,self.meta,{'data/accounts/directory.json'})

    def test_expiry(self):
        for limit in (7,30):
            for age in (-1,0,limit,limit+1):
                self.assertEqual(f.current((TODAY-timedelta(days=age)).isoformat(),limit,TODAY),0<=age<=limit)
        receipts={name:dict(blob=f.blob(f.ROOT/'data'/name),method='primary',result='confirmed',
                            source='https://example.test/fixture',date=TODAY.isoformat())
                  for group in self.meta['groups'].values() for name in group['files']}
        f.verified(self.meta,receipts,TODAY)
        sample=receipts['funds/listings.json']
        for field,value in [('method','cache'),('result','failed'),('blob','changed'),('date','2027-01-24')]:
            altered=copy.deepcopy(receipts)
            altered['funds/listings.json'][field]=value
            with self.assertRaises(ValueError):
                f.verified(self.meta,altered,TODAY)
        self.assertEqual(sample['method'],'primary')

    def test_permitted_numbers(self):
        # Keep the fixture independent of live prices and observation dates.
        fees={'fx':{'base':'EUR','period':'2026-12','rates':{'EUR':1,'USD':1.05}},
              'usClose':{'asOf':'2026-12-30','funds':{'VT':{'usd':100,'url':'market'}}},'brokers':{'IB':1}}
        update=copy.deepcopy(fees)
        update['fx'].update(period='2027-01',rates={'EUR':1,'USD':1.09})
        f.numeric(f.FEES,fees,update,TODAY)
        update['usClose'].update(asOf='2027-01-29')
        update['usClose']['funds']['VT']['usd']=102
        f.numeric(f.FEES,fees,update,TODAY)
        for change in (lambda d:d['brokers'].update(IB=2),lambda d:d['fx'].update(period='2027-03'),
                       lambda d:d['fx']['rates'].update(USD=True),lambda d:d['fx']['rates'].update(GBP=.8),
                       lambda d:d['usClose']['funds']['VT'].update(url='replacement')):
            bad=copy.deepcopy(update)
            change(bad)
            with self.assertRaises(ValueError):
                f.numeric(f.FEES,fees,bad,TODAY)
        rates={'ECB':{'period':'2026-10','markets':{'DE':['EUR',4.26]}}}
        changed={'ECB':{'period':'2026-11','markets':{'DE':['EUR',4.35]}}}
        f.numeric(f.RATES,rates,changed,TODAY)
        changed['ECB']['markets']['DE'][0]='USD'
        with self.assertRaises(ValueError):
            f.numeric(f.RATES,rates,changed,TODAY)


if __name__=='__main__':
    unittest.main()

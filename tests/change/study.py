"""Research output must keep uncertain evidence separate from working plans."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import sys
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts import study


class Study(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as temp:
            path=Path(temp)/'sample.jsonl'
            study.snapshot(ROOT/'dist',path,'focus')
            cls.records=list(study.records(path))

    def test_grouping(self):
        q=study.queue(self.records)
        self.assertEqual(len(q['top']),5)
        self.assertEqual(q['top'],[e['fact'] for e in q['tasks'] if e['fact'][0]!='rule'][:5])
        self.assertEqual(sum(q['matrix'].values()),len(self.records))
        self.assertTrue(all(t['count']==len(set(t['profiles'])) for t in q['tasks']))
        self.assertEqual(q['matrix']['additional'],195)
        self.assertTrue(any(t['fact']==['backup','CY','T212'] for t in q['tasks']))
        self.assertTrue(q['research_only'])
        self.assertEqual(len(q['models']),5)
        self.assertEqual({r['stop'] for r in q['models']},{None,'country'})
        self.assertTrue(study.queue(self.records,monthly=True)['search'])
        self.assertTrue(all(study.classify(r)=='policy' for r in self.records if r['stop']=='passport'))

    def test_catalogue_evidence_is_not_permission(self):
        h=study.catalogue([])['IE00BK5BQT80']
        self.assertTrue(any(x['broker']=='Bolero' and x['match']=='playlist' and
                            not x['broker_venue'] for x in h))
        self.assertIn('investlink',study.candidates(study.candidate_index(),'KZ',['KZ']))
        self.assertNotIn('investlink',study.candidates(study.candidate_index(),'KZ',['BY']))

    def test_catalogue_overlaps(self):
        # R164. A fresh extraction expresses unknown values as null, archive as ''.
        current=next(x for x in study.rows('matches') if x['broker']=='Bolero' and x['isin']=='IE00BK5BQT80')
        new={k:(None if v=='' else v) for k,v in current.items()}
        q=study.catalogue([new])
        self.assertEqual(len([v for v in q[current['isin']] if v['broker']=='Bolero']),1)

    def test_import_candidates(self):
        sample={'isin':'IE0000000000','broker':'X','product_id':'y','broker_venue':'z'}
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'catalogue.json'
            study.save(path,{'matches':[],'discovery':[sample],'documents':[],'checked':'2026-12-23','adapter':'trading'})
            matched,discovery=study.catalogues([path,path])
            self.assertFalse(matched)
            self.assertEqual(discovery[0]['candidates'],[sample])
            self.assertEqual(len(discovery),1)

    def test_sources(self):
        old={'sources':{'a':{'url':'https://example.org/a','sha256':'1'}}}
        self.assertFalse(study.watch(old,old))
        new=deepcopy(old)
        new['sources']['a']['sha256']='2'
        self.assertEqual(study.watch(old,new)[0]['type'],'changed')
        self.assertEqual(study.watch(old,{})[0]['type'],'missing')
        self.assertEqual(study.watch({}, {}, True)[0]['type'],'test-failure')

    def test_pairs(self):
        self.assertEqual(study.compare(self.records,reversed(self.records))['changed'],0)
        self.assertRaises(ValueError,study.compare,self.records,self.records[1:])
        self.assertRaises(ValueError,study.compare,self.records,self.records+self.records[:1])
        x=next(r for r in self.records if r['id']=='pair/PL/BY')
        self.assertRaises(ValueError,study.compare,[x],[dict(x,input='other')])
        self.assertEqual(study.compare([x],[dict(x,stop='country')])['counts'],{'lost':1})
        self.assertEqual(study.compare([dict(x,stop='country')],[x])['counts'],{'new':1})
        self.assertEqual(study.compare([x],[dict(x,critical=[])])['counts'],{'backup-gained':1})


    def test_patch(self):
        with tempfile.TemporaryDirectory() as tmp:
            report=Path(tmp)/'synthetic.json'
            out=Path(tmp)/'result'
            study.save(report,{'changes':[dict(path='brokers.T212.fx',before=.0015,after=.002)]})
            subprocess.run([sys.executable,'-B',str(ROOT/'scripts/study.py'),'compare','--focus',
                       '--fees',str(report),'--out',str(out)],check=True)
            result=study.load(out/'comparison.json')
            sample=next(x for x in result['changes'] if x['id']=='fx/DE/PL')
            self.assertEqual(sample['after']['first']['fx']-sample['before']['first']['fx'],48.75)
            self.assertTrue('higher' in sample['tags'])
            self.assertEqual(study.load(ROOT/'data/portfolios/fees.json')['brokers']['T212']['fx'],.0015)
            self.assertIn('+      "fx": 0.002', (out/'proposal.patch').read_text())


if __name__=='__main__':
    unittest.main()

"""Exercise the review process on synthetic answers, never score the planner against itself."""
from copy import deepcopy
import datetime as dt
from pathlib import Path
import re
import tempfile
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from workflow.rules import registry_records, registry_decisions
from workflow import exam, team, gate

ROOT = exam.HERE
GROUPS, CONTROL = exam.bank()
ALL = set(range(1,15))
ROLES = exam.read(ROOT/'roles.json')


class Memory(unittest.TestCase):
    def setUp(self):
        self.log = registry_records()

    def test_operating_instructions(self):
        setup=(exam.ROOT/'README.md').read_text()
        self.assertIn('DNS',setup)
        self.assertIn('workflow/start.md',setup)
        guide=(exam.ROOT/'tests/README.md').read_text()
        self.assertIn('scripts/previous.py',guide)
        self.assertIn('HEAD^',guide)
        for doc in ROOT.glob('*.md'):
            for target in re.findall(r'\]\(([^)#]+)',doc.read_text()):
                if '://' not in target:
                    self.assertTrue((doc.parent/target).exists(),(doc.name,target))

    def test_examples_are_distinct(self):
        team.verify()
        entries, _ = team.memory(self.log)
        self.assertEqual(len(entries),len(set(x['topic'] for x in entries)))
        self.assertFalse(any(x.get('replaces')==x['id'] for x in entries))

    def test_drift_conflicts_duplicates_and_aging(self):
        old = dict(self.log[-1],id='ZZ98',topic='probe',kind='fact',body='Образец для проверки памяти.',
                   date='2026-01-01',review='2026-01-02')
        new = dict(old,id='ZZ99',date='2026-01-02',body='Смена решения в тот же день.',review='2026-01-04')
        check=lambda pair:team.memory(self.log+pair,today=dt.date(2026,1,2))
        self.assertIn(old['id'],check([old])[1])
        self.assertRaises(ValueError,check,[old,new])
        self.assertRaises(ValueError,check,[old,dict(new,topic='different',body='Образец для проверки памяти!')])
        self.assertRaises(ValueError,check,[dict(old,anchor='missing-marker')])
        self.assertRaises(ValueError,check,[dict(old,source='missing.md')])
        self.assertRaises(ValueError,check,[dict(old,kind='decision'),dict(new,replaces=old['id'])])
        active,due=check([old,dict(new,replaces=old['id'])])
        self.assertNotIn(old,active)
        self.assertNotIn(old['id'],due)

    def test_changed_content_under_same_id(self):
        r=next(item for item in self.log if item['id']=='D07')
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/'requirements/allocation.md'
            src.parent.mkdir()
            src.write_text('**RISK-02** Используется только Schwab.')
            self.assertRaises(ValueError,team.memory,[r],Path(d))

    def test_input_paths(self):
        for p in ['./data/portfolios/fees.json',str(exam.ROOT/'data/portfolios/fees.json')]:
            self.assertEqual(team.areas([p]),{'fees'})

    def test_exam_topics_for_implementation(self):
        for file,expected in [('src/engine/portfolio.js.in',{3,4,7}),('data/portfolios/routing.js',{1,4,8}),
                              ('src/engine/logic.js.in',{1,8,9,10}),('requirements/rial.md',{2})]:
            with self.subTest(file=file):
                self.assertTrue(expected <= set(team.plan(team.areas([file]),'A',[],ROLES)[1]))

    def test_preflight(self):
        scope=team.areas(['data/portfolios/fees.json','data/housing/assumptions.js'])
        roles, topics, full=team.plan(scope,'A',[{'model':'A'}],ROLES)
        self.assertFalse(full)
        self.assertTrue({7,8}<=set(topics))
        self.assertTrue({3,6,8}<={r['id'] for r in roles})
        self.assertEqual(team.areas(['data/README.md']),{'docs'})
        self.assertEqual(team.plan({'docs'},'B',[{'model':'A'}],ROLES)[1:],(sorted(ALL),True))
        self.assertEqual(team.plan({'docs'},'A',[],ROLES)[1],[])
        self.assertEqual({i for a in team.ROUTES for i in [r['id'] for r in team.plan({a},'A',[],ROLES)[0]]},set(range(1,16)))

    def test_reviews(self):
        item=dict(id='f1',issue='Сценарий с двойным учётом суммы',result='fixed',
                  basis='Расхождение на 100 при сумме 100',
                  recheck=dict(agent='fresh',evidence='Повторный расчёт возвращает 100'))
        case=dict(author='dev',task='Один и тот же платёж',id='fixture',
             reviews=[dict(role=3,agent='a',evidence='Результат 200 вместо 100',findings=[item]),
                      dict(role=10,agent='b',evidence='Ручная проверка не дала 200',findings=[])],
             cross=[dict(agent='a',peer='b',evidence='Различается исходный срок'),
                    dict(agent='b',peer='a',evidence='Проверил срок и подтвердил')])
        self.assertEqual(team.check_history([case],ROLES)[1][3],1)
        self.assertRaises(ValueError,team.review,dict(case,author='a'),ROLES)
        self.assertRaises(ValueError,team.review,dict(case,cross=[]),ROLES)
        extra=dict(case['reviews'][1],agent='c')
        links=case['cross']+[dict(case['cross'][1],agent='c')]
        self.assertRaises(ValueError,team.review,dict(case,reviews=case['reviews']+[extra],cross=links),ROLES)
        self.assertRaises(ValueError,team.review,dict(case,author='dev+a'),ROLES)
        item['recheck']['agent']='b'
        self.assertRaises(ValueError,team.review,case,ROLES)
        item['result']='disputed'
        self.assertEqual(team.review(case,ROLES)[2],[item])


class Reasoning(unittest.TestCase):
    def test_coverage_and_no_key_in_packet(self):
        learn=exam.case_ids(GROUPS,CONTROL,ALL,'practice')
        reserve=exam.case_ids(GROUPS,CONTROL,ALL,'control')
        self.assertEqual((len(learn),len(reserve)),(320,70))
        self.assertFalse({x[1] for x in learn}&{x[1] for x in reserve})
        public,keys=exam.packets(GROUPS,learn+reserve,7)
        self.assertEqual(len(public),1170)
        self.assertTrue(all(set(q)=={'id','question','choices'} for q in public))
        self.assertTrue(all(keys[q['id']]['reference'] in q['choices'] for q in public))
        families={}
        for key in keys.values():
            families.setdefault(key['case'],{})[key['form']]=key
        self.assertEqual(len(families),390)
        for group in families.values():
            x,y,z=[group[t] for t in exam.FORMS]
            self.assertEqual(x['value'],z['value'])
            self.assertEqual(x['reference'],z['reference'])
            self.assertNotEqual(x['value'],y['value'])
            self.assertNotEqual(x['reference'],y['reference'])

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'session'
        exam.issue(self.path,GROUPS,CONTROL,ALL,'sample','A','test',[])
        keys=exam.read(self.path/'private/key.json')['answers']
        self.answers=[dict(id=k,choice=v['reference'],reason='Искусственный ответ для теста.') for k,v in keys.items()]
        self.marks=[dict(id=k,reasoning='yes',evidence='Искусственная оценка для теста.') for k in keys]
        self.ix=next(i for i,v in enumerate(keys.values()) if v['critical'] and v['form']=='again')

    def grade(self, past=None, agent='judge'):
        return exam.grade(self.path,agent,self.marks,GROUPS,CONTROL,past or [])

    def test_submission_integrity(self):
        self.assertRaises(ValueError,exam.seal,self.path,'agent',self.answers[:-1])
        self.assertRaises(ValueError,exam.seal,self.path,'agent',self.answers+[self.answers[0]])
        exam.seal(self.path,'solver+second',self.answers)
        for who in ('solver+second','second','other+solver','Sec-ond','SeCo_nD','sec.ond','Sec ond'):
            self.assertRaises(ValueError,self.grade,None,who)
        p=self.path/'judge/papers.json'
        exam.put(p,exam.read(p)[1:],True)
        self.assertRaises(ValueError,self.grade)

    def test_rationale_critical_drift_and_dispute(self):
        exam.seal(self.path,'candidate',self.answers)
        original=self.grade()[0]
        self.assertEqual(original['scores']['stable'],14)
        self.marks[self.ix]['reasoning']='no'
        h,errors,_=self.grade([original])
        self.assertTrue(h['critical'] and h['new_errors'])
        self.assertEqual(h['delta']['stable'],-1)
        self.assertEqual(h['delta']['choices'],0)
        self.assertEqual(len(errors),1)
        self.marks[self.ix]['reasoning']='dispute'
        self.assertEqual(self.grade()[0]['status'],'disputed')
        self.assertEqual(len(self.grade()[2]),1)

    def simulate(self, name, topics, previous=(), wrong=(), mode='practice'):
        path=self.path.parent/name
        exam.issue(path,GROUPS,CONTROL,topics,mode,'A','probe',previous)
        keys=exam.read(path/'private/key.json')['answers']
        answers,marks=[],[]
        for qid,ref in keys.items():
            fail=(ref['case'],ref['form']) in wrong or ref['form'] in wrong
            options=GROUPS[ref['case'].split('/')[0]]['choices']
            choice=next(v for v in options if v!=ref['reference']) if fail else ref['reference']
            answers.append(dict(id=qid,choice=choice,reason='Синтетическое обоснование.'))
            marks.append(dict(id=qid,reasoning='yes',evidence='Синтетическая оценка.'))
        exam.seal(path,'solver',answers)
        return exam.grade(path,'judge',marks,GROUPS,CONTROL,previous)[0],list(keys.values())

    def test_holdout_errors_remain_separate(self):
        group=sorted(CONTROL)[0]
        topic=GROUPS[group]['topic']
        failed,_=self.simulate('reserve',[topic],wrong=[(group+'/0','base')],mode='control')
        for mode,count in [('control',1),('all',1),('practice',0),('sample',0),('repeat',0)]:
            with self.subTest(mode=mode):
                papers,answers=[],{}
                exam.add_lessons(papers,answers,GROUPS,CONTROL,[failed],mode)
                self.assertEqual(len(papers),count)
                self.assertEqual(len(answers),count)

    def test_retry_retains_both_values(self):
        original,_=self.simulate('values',[8],wrong=[('local-ceiling/0','base'),('local-ceiling/0','change')])
        repeat,keys=self.simulate('repeat',[8],[original],mode='repeat')
        self.assertEqual({(k['value'],k['reference']) for k in keys},{('0','200'),('50','150')})
        self.assertEqual(len(repeat['retries']),2)

    def test_retry_does_not_cover_topic(self):
        original,_=self.simulate('fee',[7],wrong=[('order-floor/0','base')])
        partial,_=self.simulate('partial',[10,13,14],[original])
        complete,_=self.simulate('complete',[7,10,13,14],[original])
        before=dict(history=[original],memory=[],reviews=[])
        def check(run):
            gate.validate(['data/portfolios/fees.json'],'probe',before,
                          dict(history=[original,run],memory=['a'],reviews=['a']),run['bank'])
        self.assertTrue(partial['retries'])
        self.assertRaises(ValueError,check,partial)
        self.assertRaises(ValueError,check,dict(partial,topics=[7,10,13,14]))
        check(complete)
        later,_=self.simulate('later',[7],[original,complete],['retry'],'repeat')
        self.assertRaises(ValueError,gate.validate,['data/portfolios/fees.json'],'probe',before,
            dict(history=[original,complete,later],memory=['a'],reviews=['a']),complete['bank'])

    def test_compare_each_form_and_retry(self):
        a,b='move-orders/0','move-orders/1'
        old,_=self.simulate('old',[3],wrong=[(a,'base'),(b,'again')])
        new,_=self.simulate('new',[3],[old],[(b,'base'),(a,'again')])
        ok,_=self.simulate('ok',[3],[old],mode='repeat')
        bad,_=self.simulate('bad',[3],[old,ok],['retry'],'repeat')
        self.assertEqual(len(bad['new_errors']),2)
        self.assertEqual(len(new['new_errors']),2)
        self.assertEqual(bad['status'],'regressed')

    def test_gate_requires_updates(self):
        rows=dict(history=[],memory=['old'],reviews=[])
        check=lambda files,after:gate.validate(files,'r',rows,after,'b')
        check(['data/README.md'],rows)
        for file in ('./data/portfolios/fees.json', str(exam.ROOT/'data/portfolios/fees.json')):
            self.assertRaises(ValueError,check,[file],rows)

        self.assertRaises(ValueError,check,['README.md'],dict(rows,memory=['rewrite']))
        self.assertRaises(ValueError,check,['src/ui/app.js'],rows)
        self.assertRaises(ValueError,check,['src/ui/app.js'],dict(rows,memory=['old','new']))

    def test_all_is_full(self):
        self.assertEqual(exam.issue(self.path.parent/'all',GROUPS,CONTROL,[9],'all','A','test',[]),390)

    def test_fresh_model_and_wrong_answer(self):
        other=self.path.parent/'full'
        self.assertEqual(exam.issue(other,GROUPS,CONTROL,[9],'sample','B','v2',[dict(model='A',failed=[])]),390)
        a=self.answers[0]
        opts=next(q['choices'] for q in exam.read(self.path/'solve/questions.json') if q['id']==a['id'])
        a['choice']=next(i for i in opts if i!=a['choice'])
        exam.seal(self.path,'candidate',self.answers)
        h,errors,_=self.grade()
        self.assertEqual(len(errors),1)
        self.assertEqual(h['scores']['choices'],41)
        self.assertNotEqual(h['status'],'checked')


if __name__=='__main__':
    unittest.main()

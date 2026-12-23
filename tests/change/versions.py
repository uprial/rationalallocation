"""Owner-facing decisions stay distinct from trials, guesses and old instructions."""
import copy
from pathlib import Path
import subprocess
import sys
import unittest

root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root))
from workflow.rules import registry_records, registry_decisions
from workflow import team, versions
from workflow.exam import HERE, read


class Journal(unittest.TestCase):
    def setUp(self):
        self.live=team.memory(registry_records())[0]

    def test_only_active_in_plan(self):
        # R150. Historic selection numbers in D17/D18 must not leak into a new task.
        text=subprocess.check_output([sys.executable,'-B',str(HERE/'team.py'),'plan',
              '--model','GPT-6','--files','README.md'],cwd=root,text=True)
        for word in ('6.55','6.57','Выбор владельца 2.1','Сокращены восемь README'):
            self.assertNotIn(word,text)
        self.assertIn('v30',text)

    def test_until_commit(self):
        # R158. A failed hook or an abandoned commit still belongs to the old version.
        state,index=versions.versions()
        staged=versions.working(state,30)
        self.assertEqual(staged['version'],30)
        self.assertEqual(len(staged['selected']),49)
        self.assertIs(versions.working(state,state['version']),state)
        self.assertEqual(versions.working(state,31)['version'],31)

    def test_archive(self):
        state,index=versions.versions()
        self.assertGreaterEqual(state['version'],31)
        record=read(versions.ARCHIVE/'v30.json')
        self.assertEqual(len(record['selected']),49)
        self.assertEqual(len(record['forward']),14)
        self.assertEqual(len(index[30]),93)
        self.assertTrue(all(k.replace('v30.', 'v31.') in index[31] for k in record['forward']))

    def test_conflicting_names(self):
        item='- **v30.4.1** — Новая формулировка'
        for s in (item+'\n'+item.replace('Новая','Другая'),'- **v30.4.1** — ','- **v31.5.1** — Новый номер'):
            with self.assertRaises(ValueError):
                versions.choices(s,30)

    def test_missing_status_or_selection(self):
        d=read(versions.ARCHIVE/'v30.json')
        names=versions.choices((versions.ARCHIVE/'v30.md').read_text(),30)
        for edit in (lambda x:x['results'].pop(),lambda x:x['results'][0].update(status=''),
                     lambda x:x['results'][0].update(decision=''),lambda x:x['selected'].pop(),
                     lambda x:x['selected'].append('v30.999.999'),lambda x:x['results'].append(x['results'][0])):
            bad=copy.deepcopy(d)
            edit(bad)
            self.assertRaises(ValueError,versions.check_record,bad,names)

    def test_replacements(self):
        rows=registry_decisions()
        def check(values):
            return versions.verify_decisions(values,self.live,team.ROUTES,versions.versions()[0]['version'])
        active=check(rows)
        self.assertTrue(all('until' not in x and not x.get('once') for x in active))
        self.assertTrue({'primary-host','domestic-target'}<={x['topic'] for x in active})
        self.assertEqual(len(active),len({x['topic'] for x in active}))
        for replacing in (dict(active[0],text='Вторая действующая формулировка'),
                          dict(active[0],topic='unexpected'),dict(active[0],origin='hypothesis')):
            self.assertRaises(ValueError,check,rows+[replacing])
        self.assertRaises(ValueError,check,[r for r in rows if r.get('memory')!='D02'])

    def test_v31_choices_and_transfers(self):
        state,index=versions.versions()
        doc=read(versions.ARCHIVE/'v31.json')
        self.assertEqual(len(set(doc['selected'])),131)
        self.assertEqual({k.split('.')[1] for k in doc['forward']},{'11','12','13','14'})
        following=read(versions.ARCHIVE/'v32.json')
        self.assertFalse(set(doc['selected']) & set(following['selected']))
        self.assertTrue(all(k.startswith('v32.') for k in following['selected']))
        self.assertIn('v31.20.2.64',index[31])
        self.assertNotIn('v31.20.2.63',index[31])
        self.assertTrue(all('until' not in row for row in registry_decisions()))

    def test_change_at_same_number_is_refused(self):
        old={'v31.11.1':'Исследование на 12 часов'}
        versions.preserve(old,dict(old,**{'v31.11.2':'Другая тема'}))
        self.assertRaises(ValueError,versions.preserve,old,{})
        self.assertRaises(ValueError,versions.preserve,old,{'v31.11.1':'Другой вопрос'})

    def test_no_observation_in_place_of_owner(self):
        # R161. Both direct demotion and replacement must fail.
        rows=registry_decisions()
        current=versions.versions()[0]['version']
        d=next(x for x in rows if x.get('memory')=='D02')
        d['origin']='observed'
        self.assertRaises(ValueError,versions.verify_decisions,rows,self.live,team.ROUTES,current)
        d['origin']='decision'
        d=next(x for x in rows if x['topic']=='version-numbers' and 'until' not in x)
        d['until']=current+1
        rows.append(dict(d,version=current+1,origin='observed'))
        rows[-1].pop('until')
        self.assertRaises(ValueError,versions.verify_decisions,rows,self.live,team.ROUTES,current+1)

    def test_canonical_number(self):
        # R162. Leading zeros give the same owner number a second meaning.
        self.assertRaises(ValueError,versions.choices,'- **v31.11.01** — Другая формулировка',31)

    def test_move_twice(self):
        # R163. Never rewrite a closed title to point to a later discussion.
        import tempfile,json
        with tempfile.TemporaryDirectory() as folder:
            dest=Path(folder)
            for n in (30,31,32):
                key=f'v{n}.11.1'
                data=dict(version=n,closed=n<32,selected=[],results=[],unselected=[],
                          topics=[dict(id=f'v{n}.11')],tests='Проверено',
                          forward={key:f'v{n+1}.11.1'} if n<32 else {})
                (dest/f'v{n}.json').write_text(json.dumps(data))
                f=dest/f'v{n}.md'
                f.write_text(f'- **{key}** — Исследование на 12 часов')
            self.assertEqual(versions.versions(dest)[0]['version'],32)
            f.write_text(f'- **{key}** — Совсем другая тема')
            self.assertRaises(ValueError,versions.versions,dest)

    def test_only_one_choice_per_version_name(self):
        self.assertEqual(versions.choices('- **v32.1.1** — Один из вариантов',32),
                         {'v32.1.1':'Один из вариантов'})


if __name__=='__main__':
    unittest.main()

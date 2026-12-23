"""CLI в отдельном каталоге с вымышленными заданиями, историей и участниками."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from workflow import exam


class Packets(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.code = self.root/'workflow'
        self.code.mkdir()
        for file in ('packets.py', 'exam.py'):
            shutil.copyfile(exam.HERE/file, self.code/file)
        groups, control = [], []
        for topic, count in enumerate(exam.COUNTS, 1):
            for i in range(count // 5):
                key = chr(96 + topic) + chr(97 + i)
                if i == 0:
                    control.append(key)
                groups.append(dict(key=key, topic=topic, critical=False, source='https://example.org/'+key,
                    basis='Основание только для оценщика', question=key+' Остаток от деления {} на 3?',
                    again=key+' Каков остаток у {} при делении на три?', choices=['0', '1', '2'],
                    rows=[[str(n), n % 3, 'Пояснение только для оценщика'] for n in range(5)]))
        self.bank = self.code/'bank/synthetic.json'
        self.history = self.code/'history.json'
        exam.put(self.bank, groups)
        exam.put(self.code/'control.json', control)
        exam.put(self.history, [])

    def issue(self, name='exam', mode='sample'):
        self.folder = self.root/name
        exam.issue(self.folder, *exam.bank(self.code), [1, 2], mode, 'test', 'rev', exam.read(self.history))
        self.keys = exam.read(self.folder/'private/key.json')['answers']

    def cli(self, op, *args, rc=0):
        result = subprocess.run([sys.executable, '-B', self.code/'packets.py', op, self.folder, *args],
                                text=True, capture_output=True, cwd=self.root)
        self.assertEqual(result.returncode, rc, (op, result.stderr, result.stdout[:1000]))
        if rc == 2:
            self.assertNotIn('Traceback', result.stderr)
            return result.stderr
        return json.loads(result.stdout.splitlines()[0])

    def split(self, stage, size=20):
        return [Path(p) for p in self.cli(stage, '--size', str(size))]

    def rows(self, packet):
        return [dict(id=q['id'], choice=self.keys[q['id']]['reference'], reason='Условный ответ '+q['id'])
                if 'choice' not in q else dict(id=q['id'], reasoning='yes', evidence='Условная оценка '+q['id'])
                for q in reversed(exam.read(packet))]

    def accept(self, packet, agent, rows=None, rc=0):
        file = self.root/'отзыв.json'
        exam.put(file, self.rows(packet) if rows is None else rows, True)
        return self.cli('accept', agent, packet, file, rc=rc)

    def test_partial_and_swapped_parts(self):
        self.issue()
        self.cli('judge', rc=2)
        self.cli('solve', '--size', '0', rc=2)
        parts = self.split('solve')
        self.assertEqual(len(parts), 3)
        questions = [q for p in parts for q in exam.read(p)]
        self.assertCountEqual([q['id'] for q in questions], self.keys.keys())
        for q in questions:
            self.assertEqual(set(q), {'id', 'question', 'choices'})
            self.assertNotIn('оценщика', str(q))
        for p in parts:
            self.assertEqual(len({self.keys[q['id']]['form'] for q in exam.read(p)}), 1)
        p, other = parts[:2]
        x, y = self.rows(p)
        foreign = self.rows(other)[0]
        self.assertIn(foreign['id'], self.accept(p, 'Ana', [x, foreign], 2))
        self.assertIn(x['id'], self.accept(p, 'Ana', [x, x], 2))
        self.accept(p, 'Ana', [dict(x, reason='')], 2)
        self.assertCountEqual(self.cli('status')['missing'], self.keys.keys())
        self.accept(p, 'Ana', [x])
        self.assertIn(x['id'], self.accept(p, 'Ana', [x], 2))
        self.accept(other, 'A-NA', rc=2)
        self.assertIn(y['id'], self.cli('seal', rc=2))
        rest = self.split('solve', 1)
        self.assertEqual(len(rest), 5)
        for i, file in enumerate(reversed(rest)):
            self.assertNotEqual(exam.read(file)[0]['id'], x['id'])
            self.accept(file, f'agent{i}')
        self.cli('seal')
        self.cli('solve', rc=2)
        grading = self.split('judge', 4)
        self.assertEqual([len(exam.read(p)) for p in grading], [4, 2])
        for file in grading:
            for paper in exam.read(file):
                self.assertEqual(paper['reason'], 'Условный ответ '+paper['id'])
                self.assertTrue({'choice', 'reference', 'basis', 'source', 'why'} <= paper.keys())
        marks = self.rows(grading[0])
        self.accept(grading[0], 'ana', marks, 2)
        self.accept(grading[0], 'judge', self.rows(grading[1]), 2)
        self.accept(grading[0], 'judge', marks*2, 2)
        self.accept(grading[0], 'judge', [dict(marks[0], reasoning='maybe')], 2)
        self.accept(grading[0], 'judge', marks)
        self.cli('grade', '--record', rc=2)
        self.assertEqual(exam.read(self.history), [])
        last, = self.split('judge')
        self.assertEqual(exam.read(last), exam.read(grading[1]))
        self.accept(last, 'reviewer')
        self.assertEqual(self.split('judge'), [])
        self.assertEqual(self.cli('grade', '--record')['status'], 'checked')
        self.assertEqual(len(exam.read(self.history)), 1)
        self.assertEqual(self.cli('errors'), [])

    def test_changed_materials(self):
        self.issue()
        part = self.split('solve')[0]
        first = self.rows(part)[0]
        self.accept(part, 'agent', [first])
        exam.put(part, exam.read(part)[:-1], True)
        self.accept(part, 'agent', rc=2)
        for path, field in [(self.bank, 'basis'), (self.folder/'solve/questions.json', 'question')]:
            data = exam.read(path)
            exam.put(path, [dict(data[0], **{field: 'Изменённый текст задачи'}), *data[1:]], True)
            self.cli('solve', rc=2)
            exam.put(path, data, True)
        key = self.folder/'private/key.json'
        exam.put(key, dict(exam.read(key), revision='changed'), True)
        self.cli('solve', rc=2)

    def test_leaked_key_and_replaced_candidate(self):
        self.issue()
        questions = self.folder/'solve/questions.json'
        public = exam.read(questions)
        key = self.folder/'private/key.json'
        public[0]['reference'] = self.keys[public[0]['id']]['reference']
        exam.put(questions, public, True)
        exam.put(key, dict(exam.read(key), issued=exam.digest(public)), True)
        # Даже если ошибка появилась при выдаче и контрольные суммы верны.
        exam.put(self.folder/'private/issue.json', dict(lock=exam.digest(exam.read(key))), True)
        self.cli('solve', rc=2)
        self.issue('new')
        for i, file in enumerate(self.split('solve')):
            self.accept(file, f'agent{i}')
        self.cli('seal')
        seal = self.folder/'private/seal.json'
        exam.put(seal, dict(exam.read(seal), candidate='other'), True)
        self.cli('judge', rc=2)

    def test_full_resume(self):
        self.issue(mode='all')
        for i, part in enumerate(self.split('solve', 390)):
            self.accept(part, f'solver{i}', self.rows(part)[:300])
        rest = [q['id'] for part in self.split('solve', 70) for q in exam.read(part)]
        self.assertEqual(len(rest), 270)
        self.assertCountEqual(rest, self.cli('status')['missing'])

    def prepare(self, team, wrong=False, mark='yes'):
        wrong_id = None
        for i, part in enumerate(self.split('solve')):
            rows = self.rows(part)
            if wrong and i == 0:
                wrong_id = rows[0]['id']
                rows[0]['choice'] = '2' if rows[0]['choice'] != '2' else '1'
            self.accept(part, team+str(i), rows)
        self.cli('seal')
        pack, = self.split('judge')
        rows = self.rows(pack)
        next(row for row in rows if row['id'] != wrong_id)['reasoning'] = mark
        self.accept(pack, team+'judge', rows)

    def round(self, team, wrong=False, mark='yes'):
        self.prepare(team, wrong, mark)
        return self.cli('grade', '--record', rc=int(wrong or mark != 'yes'))

    def test_R151_resume_history_write(self):
        self.issue()
        self.prepare('first', wrong=True)
        blocker = self.history.with_suffix('.tmp')
        blocker.mkdir()
        self.cli('grade', '--record', rc=2)
        blocker.rmdir()
        self.assertEqual(exam.read(self.history), [])
        path = self.folder/'results.json'
        original = exam.read(path)
        self.assertEqual(original['report']['status'], 'errors')
        self.assertIn('--record', self.cli('errors', rc=2))
        exam.put(path, dict(original, failed=[]), True)
        self.cli('grade', '--record', rc=2)
        self.assertEqual(exam.read(self.history), [])
        exam.put(path, original, True)
        self.assertEqual(self.cli('grade', '--record', rc=1), original['report'])
        self.assertEqual(exam.read(path), original)
        self.assertEqual(len(self.cli('errors')), 1)
        self.cli('grade', '--record', rc=2)
        self.assertEqual(exam.read(self.history), [original['report']])

    def test_R152_key_changed_before_first_split(self):
        self.issue()
        path = self.folder/'private/key.json'
        key = exam.read(path)
        ref = next(iter(key['answers'].values()))
        ref['reference'] = '2' if ref['reference'] != '2' else '1'
        exam.put(path, key, True)
        self.cli('solve', rc=2)
        self.assertFalse((self.folder/'private/progress.json').exists())
        self.assertRaises(ValueError, exam.seal, self.folder, 'agent',
                          self.rows(self.folder/'solve/questions.json'))

    def test_first_grade_and_independent_retry(self):
        self.issue()
        folder = self.folder
        self.round('first', True, 'no')
        initial = self.cli('errors')
        self.assertEqual(len(initial), 2)
        self.assertCountEqual([k for e in initial for k in e['errors']], ['choice', 'reason'])
        for issue in initial:
            self.assertEqual(issue['first']['evidence'], 'Условная оценка '+issue['id'])
            self.assertIsNone(issue['closed_by'])
        self.cli('grade', '--record', rc=2)
        self.issue('again', 'repeat')
        self.round('first')
        self.folder = folder
        self.assertEqual(self.cli('errors'), initial)
        self.issue('fresh', 'repeat')
        last = self.round('second')
        self.folder = folder
        self.assertEqual(self.cli('errors'), [dict(e, closed_by=last['id']) for e in initial])

    def test_dispute_and_seal(self):
        self.issue()
        self.assertEqual(self.round('team', mark='dispute')['status'], 'disputed')
        self.assertEqual(exam.read(self.history), [])
        issue, = self.cli('errors')
        self.assertEqual(issue['errors'], ['dispute'])
        self.assertIsNone(issue['closed_by'])
        self.assertIn('source', issue)
        self.cli('grade', '--record', rc=2)
        self.assertEqual(exam.read(self.history), [])
        path = self.folder/'judge/papers.json'
        exam.put(path, exam.read(path)[::-1], True)
        self.cli('judge', rc=2)


if __name__ == '__main__':
    unittest.main()

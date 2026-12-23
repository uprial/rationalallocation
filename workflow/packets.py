"""Раздать билеты exam.py, принять части и продолжить прерванный экзамен."""
import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys
import tempfile

if __package__:
    from . import exam
else:
    import exam


class Session:
    def __init__(self, folder):
        self.folder = folder
        self.key = exam.read_key(folder)
        self.public = exam.read(folder/'solve/questions.json')
        self.groups, self.control = exam.bank()
        exam.require(self.key['bank'] == exam.digest([self.groups, sorted(self.control)]), 'Изменился банк')
        exam.require(self.key['issued'] == exam.digest(self.public), 'Изменены билеты')
        exam.require(all(set(q) == {'id', 'question', 'choices'} and exam.valid_text(q['question'])
                         and isinstance(q['choices'], list) and all(map(exam.valid_text, q['choices']))
                         for q in self.public), 'Вопрос содержит посторонние данные')
        self.rows = exam.index(self.public, self.key['answers'])
        self.progress = folder/'private/progress.json'
        lock = exam.digest(self.key)
        if self.progress.exists():
            saved = exam.read(self.progress)
            self.state = saved['state']
            exam.require(saved['checksum'] == exam.digest(self.state) and self.state['key'] == lock,
                         'Изменены принятые части или ключ билетов')
        else:
            self.state = dict(key=lock, parts=[], solve={}, judge={})
        self.stage = 'solve'
        seal_file = folder/'private/seal.json'
        if seal_file.exists():
            self.stage = 'judge'
            self.seal = exam.read(seal_file)
            papers = exam.read(folder/'judge/papers.json')
            if self.state['solve']:
                exam.require(self.seal['candidate'] == self.team('solve')
                             and self.rows.keys() == self.state['solve'].keys(),
                             'Состав исполнителей изменился после сдачи')
            exam.require(self.seal['lock'] == lock and self.seal['checksum'] == exam.digest(papers)
                         and ('seal' not in self.state or self.state['seal'] == exam.digest(self.seal)),
                         'Изменено после сдачи')
            self.state['seal'] = exam.digest(self.seal)
            self.rows = exam.index(papers, self.rows)
        else:
            exam.require('seal' not in self.state, 'Утрачена фиксация сдачи')
        self.done = self.state[self.stage]

    def save(self):
        # Один координатор принимает части по очереди. Замена файла атомарна.
        exam.put(self.progress, dict(state=self.state, checksum=exam.digest(self.state)), True)

    def form(self, qid):
        return self.key['answers'][qid]['form'] if self.stage == 'solve' else 'judge'

    def team(self, stage):
        return '+'.join(sorted({entry['agent'] for entry in self.state[stage].values()}))

    def split(self, size):
        exam.require(size > 0, 'Укажите положительный размер пакета')
        pending = defaultdict(list)
        for qid, row in self.rows.items():
            if qid not in self.done:
                pending[self.form(qid)].append(row)
        if not pending:
            return []
        folder = Path(tempfile.mkdtemp(prefix='pack-', dir=self.folder/self.stage))
        paths = []
        for form, rows in sorted(pending.items()):
            for i in range(0, len(rows), size):
                part = rows[i:i+size]
                path = folder/f'{form}-{i//size + 1}.json'
                exam.put(path, part)
                self.state['parts'].append(exam.digest(part))
                paths.append(str(path))
        self.save()
        return paths

    def accept(self, agent, packet, file):
        exam.require(len(exam.identities(agent)) == 1, 'Нужен один исполнитель')
        part = exam.read(packet)
        exam.require(exam.digest(part) in self.state['parts']
                     and all(self.rows.get(q['id']) == q for q in part), 'Пакет чужой или изменён')
        form = self.form(part[0]['id'])
        if self.stage == 'judge':
            exam.require(exam.identities(agent).isdisjoint(exam.identities(self.seal['candidate'])),
                         'Оценивать должен другой агент')
        for qid, item in self.done.items():
            if exam.normalized(agent) == exam.normalized(item['agent']):
                exam.require(agent == item['agent'] and self.form(qid) == form,
                             'Одному исполнителю нельзя выдавать разные формы или менять имя')
        rows = exam.read(file)
        exam.require(isinstance(rows, list) and rows and all(
            isinstance(r, dict) and exam.valid_text(r.get('id')) for r in rows), 'Нужен список с id')
        counts = Counter(r['id'] for r in rows)
        duplicates = {k for k, n in counts.items() if n > 1 or k in self.done}
        foreign = set(counts) - {q['id'] for q in part}
        exam.require(not (duplicates or foreign),
                     f'Повторы {sorted(duplicates)}, чужие билеты {sorted(foreign)}')
        for row in rows:
            qid = row['id']
            if self.stage == 'solve':
                exam.require(row.get('choice') in self.rows[qid]['choices']
                             and exam.valid_text(row.get('reason'), 10), f'Некорректный ответ {qid}')
            else:
                exam.require(row.get('reasoning') in ('yes', 'no', 'dispute')
                             and exam.valid_text(row.get('evidence'), 10), f'Некорректная оценка {qid}')
            self.done[qid] = dict(agent=agent, row=row)
        self.save()
        return dict(accepted=len(rows), remaining=len(self.rows)-len(self.done))

    def submit(self, record):
        missing = sorted(self.rows.keys() - self.done.keys())
        exam.require(not missing, f'Пропущены билеты {missing}')
        team = self.team(self.stage)
        rows = [self.done[k]['row'] for k in self.rows]
        if self.stage == 'solve':
            # Публикуем печать последней. При обрыве до неё можно повторить seal.
            with tempfile.TemporaryDirectory(dir=self.folder/'private') as temp:
                staging = Path(temp)
                exam.put(staging/'private/key.json', self.key)
                exam.put(staging/'private/issue.json', exam.read(self.folder/'private/issue.json'))
                exam.put(staging/'solve/questions.json', self.public)
                exam.seal(staging, team, rows)
                (self.folder/'judge').mkdir(exist_ok=True)
                for name in ('judge/papers.json', 'private/seal.json'):
                    (staging/name).replace(self.folder/name)
            return dict(candidate=team, count=len(rows))
        exam.require(record or not (self.folder/'results.json').exists(), 'Первая оценка уже сохранена')
        history = exam.read(exam.HERE/'history.json')
        raise SystemExit(exam.finish_grade(self.folder, team, rows, self.groups, self.control, history, record))

    def errors(self):
        result = exam.read(self.folder/'results.json')
        first = result['report']
        exam.require(first['id'] == self.key['issued'][:16] and first['bank'] == self.key['bank'],
                     'Результаты другой сессии')
        marks = [item['row'] for item in self.done.values()]
        exam.require(result['checksum'] == exam.result_checksum(first, result['failed'], result['disputes'], marks),
                     'Результаты или оценки изменены')
        history = exam.read(exam.HERE/'history.json')
        # Спорная попытка не попадает в историю. Решение принадлежит владельцу.
        exam.require(result['disputes'] or first in history,
                     'Не завершена запись в историю. Повторите grade с --record')
        later = [] if result['disputes'] else history[history.index(first)+1:]
        original = exam.identities(first['candidate']+'+'+first['judge'])
        closed = {}
        for run in later:
            if run['model'] == first['model'] and run['bank'] == first['bank'] and original.isdisjoint(
                    exam.identities(run['candidate']+'+'+run['judge'])):
                for name, passed in run['retries'].items():
                    if passed:
                        closed.setdefault(name, run['id'])
        issues = []
        for qid, paper in self.rows.items():
            mark = self.done[qid]['row']
            ref = self.key['answers'][qid]
            name = ref['case'] + ('' if ref['form'] == 'retry' else '@'+ref['form'])
            errors = []
            if mark['reasoning'] == 'dispute':
                errors.append('dispute')
            else:
                if paper['choice'] != paper['reference']:
                    errors.append('choice')
                if mark['reasoning'] == 'no':
                    errors.append('reason')
            if errors:
                issues.append(dict(id=qid, case=name, topic=ref['topic'], errors=errors,
                                   first=mark, source=paper['source'], closed_by=closed.get(name)))
        return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for op in ('solve', 'judge', 'accept', 'status', 'seal', 'grade', 'errors'):
        p = sub.add_parser(op)
        p.add_argument('folder', type=Path)
        if op in ('solve', 'judge'):
            p.add_argument('--size', type=int, default=25)
        if op == 'accept':
            p.add_argument('agent')
            p.add_argument('packet', type=Path)
            p.add_argument('file', type=Path)
        if op == 'grade':
            p.add_argument('--record', action='store_true')
    args = parser.parse_args()
    session = Session(args.folder)
    op = args.command
    if op in ('solve', 'judge', 'seal', 'grade', 'errors'):
        expected = 'solve' if op in ('solve', 'seal') else 'judge'
        exam.require(session.stage == expected, f'Текущий этап {session.stage}')
    if op in ('solve', 'judge'):
        return session.split(args.size)
    if op == 'accept':
        return session.accept(args.agent, args.packet, args.file)
    if op == 'status':
        return dict(stage=session.stage, accepted=len(session.done),
                    missing=sorted(session.rows.keys() - session.done.keys()))
    if op == 'errors':
        return session.errors()
    return session.submit(getattr(args, 'record', False))


if __name__ == '__main__':
    try:
        print(json.dumps(main(), ensure_ascii=False))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(exc, file=sys.stderr)
        sys.exit(2)

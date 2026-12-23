"""Independent case packets. Only the coordinator has the bank and both submissions."""
import argparse
from collections import Counter
import datetime as dt
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import secrets
import subprocess
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TOPICS = [
    'Модели Rial', 'Брошюра', 'Статус и переезд', 'Брокеры и хранение',
    'ETF и обычные фонды', 'Налоги', 'Комиссии и график', 'Жильё',
    'Vanguard и Schwab', 'Жизнь на капитал', 'Стресс', 'Границы',
    'Ошибочные рекомендации', 'Нехватка сведений'
]
COUNTS = [30,20,40,30,30,25,25,25,30,30,25,30,30,20]
FORMS = ('base', 'change', 'again')


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_pairs(items):
    result = {}
    for k, v in items:
        require(k not in result, f'Повтор ключа {k}')
        result[k] = v
    return result


def read(path):
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_pairs)


def put(path, obj, replace=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    if replace:
        tmp = path.with_suffix('.tmp')
        tmp.write_text(data, encoding='utf-8')
        tmp.replace(path)
    else:
        with path.open('x', encoding='utf-8') as file:
            file.write(data)


def digest(obj):
    return sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def valid_text(s, n=1):
    return isinstance(s, str) and len(s.strip()) >= n


def validate(groups):
    counts, ids, questions = Counter(), set(), set()
    for g in groups:
        key, topic = g['key'], g['topic']
        require(re.fullmatch('[a-z]+(-[a-z]+)*', key) and key not in ids, key)
        ids.add(key)
        require(type(topic) is int and 1 <= topic <= 14, key)
        url = urlsplit(g['source'])
        require(url.scheme == 'https' and url.hostname and valid_text(g['basis'], 15), key)
        require(type(g['critical']) is bool, key)
        options = g['choices']
        require(3 <= len(options) <= 6 and all(valid_text(o) for o in options)
                and len(set(o.strip().casefold() for o in options)) == len(options), key)
        rows = g['rows']
        require(len(rows) == 5 and len(set(r[0] for r in rows)) == 5, key)
        require(len(set(r[1] for r in rows)) >= 2, key)
        for value, ix, why in rows:
            require(valid_text(value) and type(ix) is int and 0 <= ix < len(options)
                    and valid_text(why, 10), (key, value))
            for field in ('question', 'again'):
                stem = g[field]
                require(stem.count('{}') == 1, (key, field))
                prompt = ' '.join(stem.replace('{}', value).lower().split())
                require(prompt not in questions, key)
                questions.add(prompt)
        counts[topic] += len(rows)
    require([counts[i] for i in range(1, 15)] == COUNTS, counts)


def bank(folder=HERE):
    groups = []
    for path in sorted((folder/'bank').glob('*.json')):
        groups.extend(read(path))
    validate(groups)
    control = set(read(folder/'control.json'))
    require(Counter(g['topic'] for g in groups if g['key'] in control)
            == Counter(range(1, 15)) and len(control) == 14, 'Контрольные группы')
    return {g['key']: g for g in groups}, control


def case_ids(groups, control, topics, mode):
    cases = []
    for key, g in groups.items():
        if g['topic'] not in topics or mode == 'control' and key not in control:
            continue
        if mode in ('practice', 'sample') and key in control:
            continue
        if mode == 'sample' and any(topic == g['topic'] for topic, *_ in cases):
            continue
        for i in range(1 if mode == 'sample' else 5):
            cases.append((g['topic'], key, i))
    require(cases, 'Пустой экзамен')
    return sorted(cases)


def packets(groups, cases, seed):
    rng = random.Random(seed)
    public, private = [], {}
    for topic, key, ix in cases:
        g = groups[key]
        rows = g['rows']
        # A counterfactual changes a single input. Choose a different decision, not just another number.
        other = next((ix + n) % len(rows) for n in range(1,len(rows))
                     if rows[(ix+n) % len(rows)][1] != rows[ix][1])
        for form in FORMS:
            variant = other if form == 'change' else ix
            val, answer, why = rows[variant]
            stem = g['again'] if form == 'again' else g['question']
            prompt = stem.replace('{}', val)
            if form == 'change':
                prompt = 'Пересчитайте при изменении одного условия с «' + rows[ix][0] + '» на «' + val + '». ' + prompt
            order = list(g['choices'])
            rng.shuffle(order)
            qid = f'{rng.getrandbits(80):020x}'
            require(qid not in private, 'Повтор билета')
            public.append(dict(id=qid, question=prompt, choices=order))
            private[qid] = dict(case=f'{key}/{ix}', form=form, topic=topic,
                                reference=g['choices'][answer], why=why, basis=g['basis'],
                                source=g['source'], critical=g['critical'], value=val)
    rng.shuffle(public)
    return public, private


def normalized(text):
    return re.sub(r'[\W_]+', '', text.casefold().replace('ё','е'))


def identities(value):
    names = [normalized(name) for name in value.split('+')]
    require(all(names) and len(names)==len(set(names)), 'Пустое или повторное имя')
    return set(names)


def lesson_items(history):
    result = {}
    for run in history:
        for entry in run.get('lessons', []):
            name = entry['origin']
            if 'form' in entry:
                name += '@' + entry['form']
            if 'exercise' in entry or name not in result:
                result[name] = entry
    return result


def add_lessons(public, answers, groups, control, history, mode):
    # The extra exercise tests the actual mistake, separately from the fixed base score.
    for name, old in lesson_items(history).items():
        family, row = old['origin'].split('/')
        if mode == 'sample' or (family in control and mode not in ('control','all')):
            continue
        if mode == 'control' and family not in control:
            continue
        g = groups[family]
        value = old.get('value', g['rows'][int(row)][0])
        _, ix, why = next(r for r in g['rows'] if r[0] == value)
        custom = old.get('exercise')
        suggestion = old['proposed'] + '. ' + old.get('reason', '')
        prompt = 'Оцените решение «' + suggestion.strip() + '». Дайте ответ и обоснуйте его. '
        q = dict(question=prompt+old.get('question',g['again'].replace('{}',value)), choices=g['choices'],
                 reference=g['choices'][ix], why=why) if not custom else custom
        opts = list(q['choices'])
        require(q['reference'] in opts and len(set(opts)) == len(opts) >= 2, name)
        secrets.SystemRandom().shuffle(opts)
        qid = secrets.token_hex(10)
        public.append(dict(id=qid, question=q['question'], choices=opts))
        answers[qid] = dict(case=name, form='retry', topic=g['topic'], reference=q['reference'],
            why=q['why'], basis=g['basis'], source=g['source'], critical=g['critical'], value=value)
    secrets.SystemRandom().shuffle(public)


def issue(folder, groups, control, topics, mode, model, revision, history):
    require(not folder.exists(), 'Нужна новая папка для каждого экзамена')
    require(valid_text(model) and valid_text(revision), 'Укажите модель и версию проекта')
    if mode == 'all' or history and history[-1]['model'] != model:
        mode, topics = 'all', set(range(1, 15))
    cases = [] if mode == 'repeat' else case_ids(groups, control, topics, mode)
    public, answers = packets(groups, cases, secrets.randbits(128))
    add_lessons(public, answers, groups, control, history, mode)
    require(public, 'Нет доступных повторных заданий')
    key = dict(model=model, revision=revision, mode=mode,
               bank=digest([groups,sorted(control)]), issued=digest(public), answers=answers)
    put(folder/'private/key.json', key)
    put(folder/'private/issue.json', dict(lock=digest(key)))
    put(folder/'solve/questions.json', public)
    return len(cases)


def read_key(folder):
    key = read(folder/'private/key.json')
    require(digest(key) == read(folder/'private/issue.json')['lock'], 'Изменён ключ после выдачи')
    return key


def index(rows, required):
    data = unique_pairs([(row['id'],row) for row in rows])
    require(set(data) == set(required), 'Неполный ответ, чужой билет или повтор')
    return data


def seal(folder, candidate, submission):
    identities(candidate)
    key = read_key(folder)
    public = read(folder/'solve/questions.json')
    require(digest(public) == key['issued'], 'Билеты изменены')
    answers = index(submission, key['answers'])
    grading = []
    for q in public:
        a = answers[q['id']]
        require(a['choice'] in q['choices'] and valid_text(a['reason'], 10), q['id'])
        ref = key['answers'][q['id']]
        grading.append(dict(**q, choice=a['choice'], reason=a['reason'],
                            **{k:ref[k] for k in ('reference','why','basis','source')}))
    put(folder/'private/seal.json', dict(candidate=candidate, checksum=digest(grading), lock=digest(key)))
    put(folder/'judge/papers.json', grading)


def grade(folder, judge, results, groups, control, history):
    grading = read(folder/'judge/papers.json')
    seal = read(folder/'private/seal.json')
    key = read_key(folder)
    require(key['bank'] == digest([groups,sorted(control)]), 'Эталоны изменились после выдачи')
    require(digest(grading) == seal['checksum'] and digest(key) == seal['lock'], 'Изменено после сдачи')
    require(identities(judge).isdisjoint(identities(seal['candidate'])),
            'Оценивать должен другой агент')
    marks = index(results, key['answers'])
    scores = Counter()
    retests, lessons = {}, {}
    cases, failures, questions = {}, [], []
    for paper in grading:
        qid = paper['id']
        mark = marks[qid]
        require(mark['reasoning'] in ('yes','no','dispute') and valid_text(mark['evidence'], 10), qid)
        ref = key['answers'][qid]
        name, form = ref['case'], ref['form']
        correct = paper['choice'] == ref['reference']
        reasoned = mark['reasoning'] == 'yes'
        if mark['reasoning'] == 'dispute':
            questions.append(dict(case=name, form=form, evidence=mark['evidence'], source=ref['source'],
                                  question=paper['question'], proposed=ref['reference']))
        if form == 'retry':
            retests[name] = correct and reasoned
            if not retests[name]:
                failures.append(dict(**ref, choice=paper['choice'], evidence=mark['evidence']))
            continue
        scores['choices'] += correct
        scores['reasons'] += reasoned
        scores[form] += correct and reasoned
        cases.setdefault(name, {})[form] = (paper['choice'], correct and reasoned)
        if not (correct and reasoned):
            failures.append(dict(**ref, choice=paper['choice'], evidence=mark['evidence']))
            lessons[name, form] = dict(origin=name, form=form, value=ref['value'],
                question=paper['question'], proposed=paper['choice'], reason=paper['reason'],
                evidence=mark['evidence'])
    # Only give stability credit for two correct, independently justified answers.
    for name, forms in cases.items():
        a, b, c = [forms[f] for f in FORMS]
        scores['stable'] += a[1] and c[1] and a[0] == c[0]
        scores['direction'] += a[1] and b[1] and a[0] != b[0]
    failed = sorted({f['case'] for f in failures if f['form'] != 'retry'})
    critical = sorted({f['case'] for f in failures if f['critical']})
    old = next((h for h in reversed(history) if h['bank'] == key['bank']
                and h['scope'] == digest(sorted(cases))), None)
    changes = {metric:scores[metric]-old['scores'].get(metric, 0) for metric in scores} if old else {}
    # Matched totals can conceal a new error in a different form or a failed retest.
    new_errors = []
    if old:
        prior = {(x['origin'], x.get('form', 'base')) for x in old['lessons']}
        new_errors.extend(f'{name}@{form}' for name, form in sorted(lessons.keys()-prior))
    for name, ok in retests.items():
        previous = next((h['retries'][name] for h in reversed(history)
                         if h['bank']==key['bank'] and name in h['retries']), None)
        if previous is not None:
            changes['retry:'+name] = int(ok) - int(previous)
            if previous and not ok:
                new_errors.append('retry:'+name)
    worse = bool(new_errors or any(v < 0 for v in changes.values()))
    if questions:
        status = 'disputed'
    elif critical:
        status = 'critical'
    elif worse:
        status = 'regressed'
    elif failures:
        status = 'errors'
    else:
        status = 'checked'
    control_cases = {k for k in cases if k.split('/')[0] in control}
    report = dict(id=key['issued'][:16], date=dt.date.today().isoformat(),
        model=key['model'], revision=key['revision'], mode=key['mode'], bank=key['bank'],
        scope=digest(sorted(cases)), topics=sorted({r['topic'] for r in key['answers'].values() if r['form']=='base'}),
        candidate=seal['candidate'], judge=judge, count=len(cases), scores=dict(scores),
        failed=failed, critical=critical, status=status, previous=old['id'] if old else None,
        retries=retests, lessons=list(lessons.values()), delta=changes, new_errors=new_errors, control=len(control_cases),
        control_passed=len(control_cases - set(failed)))
    return report, failures, questions


def result_checksum(report, failed, disputes, marks):
    return digest([report, failed, disputes, sorted(marks, key=lambda mark: mark['id'])])


def finish_grade(folder, judge, marks, groups, control, history, record):
    report, failed, disputes = grade(folder, judge, marks, groups, control, history)
    if record:
        require(not any(h['id'] == report['id'] for h in history), 'Уже учтено')
        path = folder/'results.json'
        resume = path.exists()
        if resume:
            saved = read(path)
            require(not saved['disputes'], 'Спорная оценка сохранена. Нужно решение владельца')
            # Сбой между двумя записями. Сверяем всю попытку, сохраняя исходную дату.
            report['date'] = saved['report']['date']
        result = dict(report=report, failed=failed, disputes=disputes,
                      checksum=result_checksum(report, failed, disputes, marks))
        if resume:
            require(saved == result, 'Изменены результаты или оценки. История не обновлена')
        else:
            put(path, result, True)
        if not disputes:
            put(HERE/'history.json', [*history, report], True)
    print(json.dumps(report, ensure_ascii=False))
    if record and disputes:
        print('На ручное утверждение владельцу:', json.dumps(disputes, ensure_ascii=False))
    return int(report['status'] != 'checked' or bool(failed))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('check')
    a = sub.add_parser('issue')
    a.add_argument('folder', type=Path)
    a.add_argument('--model', required=True)
    a.add_argument('--mode', choices=['practice','sample','control','all','repeat'], default='practice')
    a.add_argument('--topics', nargs='+', type=int, choices=range(1,15), default=list(range(1,15)))
    for op in ('seal', 'grade'):
        a = sub.add_parser(op)
        a.add_argument('folder', type=Path)
        a.add_argument('agent')
        a.add_argument('file', type=Path)
        if op == 'grade':
            a.add_argument('--record', action='store_true')
    args = parser.parse_args()
    groups, control = bank()
    history_file = HERE/'history.json'
    history = read(history_file)
    if args.command == 'check':
        for i, count in enumerate(COUNTS, 1):
            print(i, TOPICS[i-1], count)
        return
    if args.command == 'issue':
        revision = subprocess.check_output(['git','rev-parse','HEAD'], cwd=ROOT, text=True).strip()
        n = issue(args.folder, groups, control, args.topics, args.mode, args.model, revision, history)
        print(n, 'базовых задач, всего форм с повторами', len(read(args.folder/'solve/questions.json')), args.folder/'solve/questions.json')
    elif args.command == 'seal':
        seal(args.folder, args.agent, read(args.file))
        print(args.folder/'judge/papers.json')
    else:
        raise SystemExit(finish_grade(args.folder, args.agent, read(args.file),
                                      groups, control, history, args.record))


if __name__ == '__main__':
    main()

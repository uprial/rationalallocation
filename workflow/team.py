"""Select independent reviewers and check the curated record of their work."""
import argparse
from collections import Counter
import datetime as dt
from fnmatch import fnmatch
from pathlib import Path
import re

if __package__:
    from .rules import registry_records, registry_decisions
    from .exam import HERE, ROOT, normalized, identities, read, require, put, valid_text, bank, digest
else:
    from rules import registry_records, registry_decisions
    from exam import HERE, ROOT, normalized, identities, read, require, put, valid_text, bank, digest


# Match the affected decision, including changes to working data. A README is editorial.
ROUTES = {
    'portfolio': ('*/allocation.md','*/rial.md','data/rial/*','data/portfolios/selection.js',
                  'data/portfolios/routing.js','src/engine/portfolio.js.in','src/engine/logic.js.in'),
    'risk': ('data/questionnaires/*','src/engine/logic.js.in','*/allocation.md'),
    'access': ('data/geography/*','data/accounts/*','data/markets/*','*/profile.md','*/execution.md',
               'src/engine/portfolio.js.in','src/engine/accounts.js.in','src/engine/geography.js.in',
               'src/engine/registry.js.in','src/engine/review.js.in'),
    'brokers': ('data/accounts/*','*/execution.md','data/portfolios/routing.js','src/engine/accounts.js.in',
                'src/engine/registry.js.in','src/engine/portfolio.js.in','src/engine/review.js.in'),
    'instruments': ('data/markets/*','data/funds/*','data/portfolios/selection.js','data/portfolios/deposits.json',
                    '*/execution.md','src/engine/catalog.js.in','src/engine/portfolio.js.in','src/engine/review.js.in'),
    'fees': ('src/engine/portfolio.js.in','data/portfolios/fees.json','data/portfolios/cadence.js','data/portfolios/forecast.js'),
    'housing': ('data/housing/*','data/portfolios/routing.js','*/housing.md','src/engine/logic.js.in'),
    'goal': ('data/portfolios/forecast.js','data/portfolios/scenarios.js','data/portfolios/cadence.js','src/engine/portfolio.js.in'),
    'tax': ('*tax*','*/taxation/*','requirements/profile.md','data/geography/*','src/engine/geography.js.in'),
    'product': ('src/ui/*','src/templates/*','*/product.md','*/profile.md','*/rial.md'),
    'sources': ('data/research/*','data/sources/*','tests/sources/*'),
    'quality': ('tests/*','*/quality.md'),
    'process': ('workflow/*','AGENTS.md'),
    'engineering': ('scripts/*','.githooks/*','package*.json','.github/*','requirements.txt'),
    'docs': ('*.md',),
}
EXAMS = {'portfolio':[1,2,5,12], 'risk':[1,9,12], 'access':[3,14], 'brokers':[3,4],
         'instruments':[1,5], 'fees':[7,10], 'housing':[8,10], 'goal':[10,11,12], 'tax':[6,14]}
KINDS = {'fact','decision','inference','assumption','hypothesis','open'}


def canonical(path):
    return (ROOT/path).resolve().relative_to(ROOT).as_posix()


def areas(paths):
    result = set()
    for supplied in paths:
        path = canonical(supplied)
        if Path(path).name == 'README.md':
            result.add('docs')
            continue
        found = {k for k, masks in ROUTES.items() if any(fnmatch(path, m) for m in masks)}
        if not found and path.startswith(('src/engine/', 'data/portfolios/')):
            found.update(EXAMS)
        result.update(found or {'engineering'})
    return result


def fingerprint(r, root=ROOT):
    raw = r['source']
    require(not raw.startswith('git:'), 'Для действующей записи нужна доступная опора')
    file, _, item = raw.partition('#')
    path = (root/file).resolve()
    require(path.is_relative_to(root) and path.is_file(), raw)
    text = path.read_text()
    if item:
        lines = [line for line in text.splitlines() if '**'+item+'**' in line]
        require(len(lines) == 1, raw)
        text = lines[0]
    if 'anchor' in r:
        require(text.count(r['anchor']) == 1, 'Изменилась опора '+r['id'])
        if not item:
            text = next(line for line in text.splitlines() if r['anchor'] in line)
    return digest(text)


def memory(records, root=ROOT, today=None):
    today = today or dt.date.today()
    ids, active, seen, expired = set(), {}, set(), []
    for r in records:
        key, subject, kind = r['id'], r['topic'], r['kind']
        require(key not in ids and re.fullmatch('[A-Z]+[0-9]+',key), key)
        ids.add(key)
        require(re.fullmatch('[a-z]+(-[a-z]+)*',subject) and r['area'] in ROUTES and kind in KINDS, key)
        require(valid_text(r['body'],10) and valid_text(r['reason'],10), key)
        require(kind != 'open' or valid_text(r.get('next'),10),key)
        date = dt.date.fromisoformat(r['date'])
        require(normalized(r['body']) not in seen, 'Дубль '+key)
        seen.add(normalized(r['body']))
        prior = active.get(subject)
        if prior:
            require(r.get('replaces') == prior['id'] and prior['date'] <= r['date'],
                    f'Конфликт {subject}, отметьте прежнее решение')
            require(prior['kind'] != 'decision' or kind == 'decision', 'Нельзя подменить решение гипотезой')
        else:
            require('replaces' not in r,key)
        active[subject] = r
        if 'review' in r:
            require(dt.date.fromisoformat(r['review']) > date, key)
    for r in active.values():
        require(r.get('fingerprint') == fingerprint(r, root), 'Изменился источник '+r['id']+' '+r['source'])
        if r.get('review','9999-12-31') <= today.isoformat():
            expired.append(r['id'])
    return list(active.values()), expired


def plan(scopes, model, history, roles):
    require(scopes and scopes <= set(ROUTES), 'Укажите область или пути')
    chosen = [r for r in roles if scopes.intersection(r['areas'])]
    if len(chosen) == 1:
        chosen.append(next(r for r in roles if r['id'] in (13,14) and r not in chosen))
    topics = {t for s in scopes for t in EXAMS.get(s, [])}
    if topics:
        topics.update([13,14])
    changed_model = bool(history and model and history[-1]['model'] != model)
    if changed_model:
        topics = set(range(1,15))
    return chosen, sorted(topics), changed_model


def review(record, roles):
    """Check independent identities before accepting evidence or crediting a finding."""
    by_id = {r['id']:r for r in roles}
    authors = identities(record['author'])
    members, findings, critics = {}, {}, set()
    reviewed = set()
    require(all(authors) and valid_text(record['task']), 'Нужны автор и задача')
    for row in record['reviews']:
        who = normalized(row['agent'])
        require(who and '+' not in row['agent'] and who not in authors and who not in members,'Разные автор и проверяющие')
        require(row['role'] in by_id and valid_text(row['evidence'],12),'Нет проверяемого основания')
        members[who] = row['role']
        for finding in row['findings']:
            require(finding['id'] not in findings and valid_text(finding['issue'],12),'Дубль находки')
            findings[finding['id']] = (row['role'],finding)
    require(len(members)>=2, 'Нужны независимые заключения для перекрёстной проверки')
    for cross in record['cross']:
        agent, peer = normalized(cross['agent']), normalized(cross['peer'])
        require(agent in members and peer in members and agent != peer, 'Нужна взаимная критика')
        require(valid_text(cross['evidence'],12),'Нет аргумента')
        critics.add(agent)
        reviewed.add(peer)
    require(critics == members.keys() == reviewed, 'Не все проверили чужое заключение')
    confirmed, pending = Counter(), []
    for key, (role, f) in findings.items():
        require(f['result'] in ('fixed','dismissed','disputed') and valid_text(f['basis'],12), key)
        if f['result'] == 'disputed':
            pending.append(f)
        elif f['result'] == 'fixed':
            new = normalized(f['recheck']['agent'])
            require(new and new not in members and new not in authors and '+' not in f['recheck']['agent'], 'Нужен новый проверяющий')
            require(valid_text(f['recheck']['evidence'],12), 'Нужно подтверждение исправления')
            confirmed[role] += 1
    return Counter(members.values()), confirmed, pending


def check_history(log, roles):
    ids, reviews, fixes, pending = set(), Counter(), Counter(), []
    for record in log:
        require(record['id'] not in ids, 'Повтор проверки')
        ids.add(record['id'])
        n, k, disputes = review(record, roles)
        reviews.update(n)
        fixes.update(k)
        pending.extend(disputes)
    return reviews, fixes, pending


def verify():
    records = registry_records()
    active, expired = memory(records)
    roles = read(HERE/'roles.json')
    require([r['id'] for r in roles] == list(range(1,16)), 'Состав группы')
    for r in roles:
        require(set(r['areas']) <= ROUTES.keys() and r['areas'] and valid_text(r['task'],30),r['id'])
    groups, control = bank()
    session_ids = set()
    for h in read(HERE/'history.json'):
        require(h['id'] not in session_ids and identities(h['candidate']).isdisjoint(identities(h['judge'])), 'Повтор или самооценка')
        require(h['previous'] is None or h['previous'] in session_ids, 'Нет предыдущего результата')
        session_ids.add(h['id'])
        require(set(h['critical']) <= set(h['failed']) | set(h['retries']), h['id'])
        for case in h['failed']:
            key, n = case.split('/')
            require(key in groups and int(n) in range(5), case)
        require((0 < h['count'] <= 390 or (h['mode']=='repeat' and h['count']==0 and h['retries'])) and all(0 <= v <= h['count']*(3 if k in ('choices','reasons') else 1)
                  for k,v in h['scores'].items()), h['id'])
    checks, fixes, pending = check_history(read(HERE/'reviews.json'),roles)
    print(f'Требований и оснований с идентификатором {len(active)}, экспертов {len(roles)}, групп задач {len(groups)}')
    if expired:
        print('Срок сверки наступил, заново подтвердите перед использованием:', *expired)
    for item in pending:
        print('Владельцу на решение:',item['issue'],item['basis'])
    return checks, fixes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command',required=True)
    for op in ('check','stats'):
        sub.add_parser(op)
    f = sub.add_parser('fingerprint')
    f.add_argument('source')
    f.add_argument('--anchor')
    record = sub.add_parser('record')
    record.add_argument('file',type=Path)
    p = sub.add_parser('plan')
    p.add_argument('--areas',nargs='*',choices=ROUTES,default=[])
    p.add_argument('--model',required=True)
    p.add_argument('--files',nargs='*',default=[])
    p.add_argument('--packets',type=Path)
    args = parser.parse_args()
    if args.command=='fingerprint':
        record = dict(source=args.source)
        if args.anchor:
            record['anchor'] = args.anchor
        print(fingerprint(record))
        return
    checks, fixes = verify()
    roles = read(HERE/'roles.json')
    if args.command=='record':
        path = HERE/'reviews.json'
        log = [*read(path), read(args.file)]
        _,_,pending = check_history(log, roles)
        put(path,log,True)
        if pending:
            print('Показать владельцу:',pending)
    if args.command == 'stats':
        for role in roles:
            i=role['id']
            print(f"3.{i} {role['title']}. Проверок {checks[i]}, подтверждено исправлений {fixes[i]}")
    if args.command != 'plan':
        return
    scopes = areas(args.files) | set(args.areas)
    chosen, topics, full = plan(scopes,args.model,read(HERE/'history.json'),roles)
    active, expired = memory(registry_records())
    if __package__:
        from .versions import overview
    else:
        from versions import overview
    state,rules,topics_open,definitions=overview(active,ROUTES,scopes | {'quality','process'})
    notes=[r for r in active if r['area'] in scopes and r['kind']!='decision']
    for d in rules:
        notes.append(dict(id='v'+str(d['version']),kind=d['origin'],body=d['text'],source=d['source']))
    for r in notes:
        print(r['id'],r['kind'],r['body'],r.get('next',''),r['source'])
    print('Открыта v'+str(state['version']))
    for t in topics_open:
        if scopes.intersection(t['areas']):
            print(t['id'],t['title'])
            for k in state['selected']:
                if k.startswith(t['id']+'.'):
                    print('Выбрано',k,definitions[state['version']][k])
    for r in chosen:
        print(f"3.{r['id']} {r['title']}.",r['task'])
        if args.packets:
            put(args.packets/f"role-{r['id']}.json",dict(role=r,paths=args.files,context=notes,
                refresh=expired, instruction='Изучи задачу самостоятельно. Для каждого вывода дай источник или воспроизводимый пример.'))
    if topics:
        print('Экзамен до изменения:', 'полный' if full else 'по темам', *topics)
    else:
        print('Инвестиционные расчёты не затронуты.')


if __name__ == '__main__':
    main()

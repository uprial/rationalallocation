"""Verify the project memory and the exam for the specific change being committed."""
from pathlib import Path
import json
import subprocess
import sys
if __package__:
    from .versions import transition
    from .exam import HERE, read, require, bank, digest, case_ids
    from .team import areas, plan, canonical
else:
    from versions import transition
    from exam import HERE, read, require, bank, digest, case_ids
    from team import areas, plan, canonical


def validate(paths, revision, before, after, fingerprint):
    paths = [canonical(p) for p in paths]
    for name in before:
        require(before[name] == after[name][:len(before[name])],
                f'Не переписывайте историю {name}. Добавьте новую запись.')
    business = [p for p in paths if Path(p).name != 'README.md' and
                p.startswith(('src/', 'data/', 'requirements/')) and not p.startswith('data/research/')]
    if not business:
        return
    require(len(after['memory']) > len(before['memory']), 'Обновите память после изменения продукта')
    require(len(after['reviews']) > len(before['reviews']), 'Нет независимой проверки этой правки')
    investment = [p for p in business if p.startswith(('src/engine/', 'data/', 'requirements/'))]
    _, topics, _ = plan(areas(investment),None,[],read(HERE/'roles.json')) if investment else ([], [], False)
    if not topics:
        return
    # The result remains attached to the pre-edit revision, including when a rerun is needed.
    current = [h for h in after['history'] if h['revision'] == revision and h['bank'] == fingerprint]
    runs = [h for h in current if h['mode'] in ('practice','all')]
    require(runs and set(topics) <= set(runs[-1]['topics']),
            'Нужен экзамен до изменения для разделов '+str(topics))
    result = runs[-1]
    require(all(run['status']=='checked' for run in current[current.index(result)+1:]),
            'После экзамена обнаружена новая ошибка, повторите нужные темы')
    groups, control = bank()
    cases = case_ids(groups,control,result['topics'],result['mode'])
    require(result['scope'] == digest(sorted(f'{key}/{n}' for _,key,n in cases))
            and result['count'] == len(cases), 'Неполное покрытие заявленных тем')
    require(result['status']=='checked' and not result['failed'] and all(result['retries'].values()),
            'Проверьте ошибки и повторите экзамен')


def check(repo, base, tip=None):
    def git(*args):
        return subprocess.check_output(['git', *args],cwd=repo,text=True)
    names = ('memory','reviews','history')
    available = git('ls-tree','-r','--name-only',base,'workflow/').splitlines()
    if 'workflow/memory.json' not in available:
        return  # the earlier revision predates the first memory snapshot
    paths = git('diff','--no-renames','--name-only',base,*( [tip] if tip else ['--cached'] )).splitlines()
    transition(git,base,paths)
    before = {name:json.loads(git('show',base+':workflow/'+name+'.json')) for name in names}
    after = {name:read(HERE/(name+'.json')) for name in names}
    groups, control = bank()
    validate(paths,git('rev-parse',base).strip(),before,after,digest([groups,sorted(control)]))


if __name__ == '__main__':
    check(*sys.argv[1:])

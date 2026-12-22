"""Independent browser cases. Reuse an interaction only when answers AND actions match."""
from pathlib import Path
import json
from rendered import high, profile

matrix = json.loads((Path(__file__).parent.parent / 'fixtures/regions.json').read_text())
eu = matrix['EU']
states = {**eu, **matrix['FVEY']}
regional = {**eu, 'GB': states['GB'], **matrix['otherEurope'], **matrix['additional']}
passports = ('RU', 'BY', 'RU+BY', 'BY+RU')
assert len(eu) == 27 and set(matrix['FVEY']) == {'AU', 'CA', 'NZ', 'GB', 'US'}
assert len(states) == 32 and len(regional) == 56


def mode(country):
    return 'permit-temporary' if country in eu else 'basic'


def labels(opts):
    if '--regions' in opts:
        for country in sorted(regional):
            for p in ('RU', 'BY'):
                yield country, p, mode(country), 0
        for p in sorted(regional):
            yield 'AE', p, 'basic', 0
        return

    focus = '--focus' in opts
    smoke = '--smoke' in opts
    paired = '--paired' in opts or '--live' in opts
    if not focus and '--ru-by' not in opts:
        for c in states:
            ids = ['RU', 'BY'] if paired else ['RU', c, 'RU+' + c, 'RU+US', 'BY', 'IN', 'UA', 'BR', 'RU+BY']
            for p in ids:
                if not smoke or p == 'RU' and c in ('DE', 'LT', 'US', 'CA', 'GB', 'AU', 'NZ'):
                    yield c, p, 'basic', 0
        for c in ('DE', 'LT', 'AU', 'CA', 'NZ', 'US', 'GB'):
            yield c, 'RU', 'monthly', 0
        for c in ('AU', 'CA'):
            yield c, 'RU', 'home', 1
        for c in ('LT', 'DE', 'PL', 'ES', 'BE', 'SE'):
            yield c, 'RU', 'change', 0
        yield 'LT', 'RU', '836', 0
        yield 'DE', 'DE+RU', '840', 0
        yield 'LT', 'LT', '846', 1

    for c in states:
        if not focus:
            for p in passports:
                yield c, p, mode(c), 0
        if c in eu and (c in ('LT', 'PL', 'CY') or not (focus or smoke)):
            for p in ('RU', 'BY'):
                for status in ('temporary', 'permanent', 'none', 'citizen'):
                    yield c, p + ('+' + c if status == 'citizen' else ''), 'permit-' + status, 0


def make_cases(opts):
    units = regional if '--regions' in opts else states
    result = []
    for case in dict.fromkeys(labels(opts)):
        c, p, action, housing = case
        v = profile(c, p, units[c], keyboard=True, housing=housing)
        if action in ('836', '840'):
            v.update(high, until=25)
        if action == '846':
            v.update(capital=432000, until=0, duration=60, currency='USD', net=0)
        if action == 'monthly':
            v.update(capital=3000)
        if action in ('permit-permanent', 'permit-none'):
            v['permit'] = action[7:]
        result.append((case, v))
    return result


def group_cases(opts):
    groups = {'regional-checkout' if '--regions' in opts else 'checkout': make_cases(opts)}
    if '--combined' in opts:
        groups['regional-checkout'] = make_cases(['--regions'])
    jobs = {}
    for group, cases in groups.items():
        for case, answers in cases:
            identity = (json.dumps(answers, sort_keys=True), case[2] == 'change')
            jobs.setdefault(identity, (answers, []))[1].append((group, case))
    return groups, list(jobs.values())

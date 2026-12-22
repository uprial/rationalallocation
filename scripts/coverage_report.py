"""Trace requirements to executable suites. Never count an unexecuted suite as passed."""
from collections import Counter
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
ITEM = re.compile(r'- \*\*([A-Z]+-\d{2,})\*\* (.+) <!-- checks: (.+) -->')


def requirements():
    result, texts = {}, set()
    for path in sorted((ROOT / 'requirements').glob('*.md')):
        if path.name == 'README.md':
            continue
        for line in path.read_text().splitlines():
            if not line or line.startswith('#'):
                continue
            match = ITEM.fullmatch(line)
            if not match:
                raise ValueError(f'{path.name} — отсутствует номер или привязка тестов')
            key, text, checks = match.groups()
            terms = ' '.join(text.lower().split())
            if key in result or terms in texts:
                raise ValueError(f'Повтор номера или требования {key}')
            texts.add(terms)
            tests = [] if checks == 'manual' else checks.split()
            if len(set(tests)) != len(tests):
                raise ValueError(f'Повтор проверки для {key}')
            for name in tests:
                target = (ROOT / 'tests' / name).resolve()
                if not target.is_relative_to(ROOT / 'tests') or not target.is_file() or target.suffix not in ('.py', '.cjs'):
                    raise ValueError(f'{key} — нет теста {name}')
            result[key] = dict(file=path.name, text=text, checks=tests)
    if not result:
        raise ValueError('Нет требований')
    return result


def report(out, phase, passed):
    items = requirements()
    summary = Counter()
    table = []
    for key, row in items.items():
        checks = row['checks']
        missing = [k for k in checks if k not in passed]
        status = ('Вручную' if not checks else 'Все' if not missing else
                  'Пропуск' if len(missing) == len(checks) else 'Часть')
        row.update(status=status, pending=missing)
        summary[status] += 1
        table.append(f"| {key} | {status} | {', '.join(checks) or '—'} | {', '.join(missing) or '—'} |")
    shared = {}
    if 'change/all.cjs' in passed:
        shared = json.loads((out / 'shared-inputs.json').read_text())
    result = dict(phase=phase, total=len(items), linked=sum(bool(x['checks']) for x in items.values()),
                  statuses=summary, requirements=items, sharing=shared)
    if 'change/data.py' in passed:
        result['inventory'] = json.loads((out / 'inventory.json').read_text())
    heading = [f'# Проверка требований · {phase}', '',
               f"Всего {len(items)}. С тестами {result['linked']}. Вручную {summary['Вручную']}.",
               f"Прошли все связанные наборы для {summary['Все']} требований, часть для {summary['Часть']}. "
               f"Ни один связанный набор не запускался для {summary['Пропуск']}.",
               'Привязка набора к требованию сама по себе не подтверждает каждую формулировку.', '']
    if shared:
        heading.append(f"Разных расчётов {shared['calculated']}. Повторно использовано {shared['reused']} планов.")
    if 'inventory' in result:
        heading.append('Повторов ключей, адресов и листингов в рабочих справочниках не найдено.')
    heading.extend(['', '| Номер | Пройдено | Связанные тесты | Не запущены |', '|---|---|---|---|'])
    (out / 'coverage.md').write_text('\n'.join(heading + table) + '\n')
    (out / 'requirements.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(heading[2], heading[3])

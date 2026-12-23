"""Schedule each suite once. Local runs cannot accidentally target production."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from previous import previous
from study import watch
from coverage_report import report
from build import build, ROOT, ENTRIES

if not __debug__:
    raise SystemExit('Python assertions are disabled. Unset PYTHONOPTIMIZE and remove -O.')

TESTS = ROOT / 'tests'
PHASES = ('logic', 'change', 'push', 'tier0', 'checkout', 'browser', 'sources', 'release', 'files', 'published')
parser = argparse.ArgumentParser()
parser.add_argument('phase', choices=PHASES)
phase = parser.parse_args().phase
regular = phase in ('change', 'push')
live = phase in ('files', 'published')
env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
out = Path(env.get('QA_OUT') or ROOT / 'reports' / phase).resolve()
out.mkdir(parents=True, exist_ok=True)
if phase == 'published':
    # Never accept stale local files from a previous (possibly interrupted) run.
    out = Path(tempfile.mkdtemp(prefix='pair-', dir=out))
env['QA_OUT'] = str(out)
env.pop('RA_FIXTURE', None)
if live:
    env['SITE'] = env.get('SITE', ENTRIES['origin']).rstrip('/') + '/'
else:
    env.pop('SITE', None)


passed = set()


def run(script, *args):
    print(f"\n== {script} {' '.join(args)} ==", flush=True)
    prefix = ['node'] if script.endswith('.cjs') else [sys.executable, '-Bu']
    # Fail explicitly instead of leaving a hung browser running indefinitely.
    timeout = int(env.get('RA_SUITE_TIMEOUT', '900'))
    try:
        subprocess.run([*prefix, str(TESTS / script), *args], env=env, cwd=env['QA_OUT'], check=True, timeout=timeout)
        passed.add(script)
        if script == 'change/all.cjs':
            suites = json.loads((out / 'shared-inputs.json').read_text())['suites']
            passed.update('change/' + name for name in suites)
    except subprocess.TimeoutExpired as exc:
        raise SystemExit(f'{script} {args} timed out after {timeout}s. Check the browser runtime and network.') from exc


def browser(test, *args):
    run('browser/' + test + '.py', *args)


def engines():
    default = 'chromium,chrome,edge,firefox,webkit' if phase == 'release' else 'chromium'
    names = list(dict.fromkeys(env.get('RA_ENGINES', default).split(',')))
    if 'chromium' not in names or not set(names) <= set('chromium,chrome,edge,firefox,webkit'.split(',')):
        raise ValueError('RA_ENGINES requires chromium, optionally chrome,edge,firefox,webkit')
    for name in names:
        if name in ('chrome', 'edge'):
            binary = env.get(name.upper()) or shutil.which('google-chrome' if name == 'chrome' else 'microsoft-edge')
            if not binary or not os.access(binary, os.X_OK):
                raise RuntimeError(f'{name} missing. Set {name.upper()} or explicitly limit RA_ENGINES.')
            env[name.upper()] = binary
        yield name


def verify():
    build()  # Includes the independent Tier 0 checks.
    passed.update({'change/tier0.cjs','change/mandate.cjs','change/averaging.cjs'})
    if regular or phase in ('logic', 'release', 'published'):
        with previous(ROOT, env):
            run('change/brochure.cjs')
    if live:
        run('published/verify_live.py')
    if regular or phase in ('logic', 'release'):
        run('change/agent_checks.py')
        for script in ('versions.py','structure.py','freshness.py','packets.py','evidence.py','study.cjs','study.py'):
            run('change/'+script)
        run('change/parity.py')
        run('change/reachability.cjs')
        run('change/routes.cjs')
        run('change/pruning.py')
        run('change/all.cjs')
        run('change/data.py')
    if regular or phase in ('tier0', 'browser', 'checkout', 'release', 'published'):
        if not shutil.which('chromium'):
            raise RuntimeError('Chromium is required. Install it or run the smaller npm run test:logic suite.')
        if phase == 'published':
            site = env.pop('SITE')
            (out / 'local').mkdir()
            env['QA_OUT'] = str(out / 'local')
            browser('original_ui')
            browser('webtest')
            browser('checkout', '--combined', '--paired')
            env['SITE'] = site
            (out / 'live').mkdir()
            env['QA_OUT'] = str(out / 'live')
        if regular or phase in ('release', 'published'):
            for name in ('audit_ui', 'journey', 'original_ui'):
                browser(name)
        if phase in ('browser', 'release', 'published'):
            for engine in engines():
                browser('tier0_ui', engine)
                browser('browser', engine)
            browser('webtest', *([env['SITE']] if live else []))
        if regular or phase == 'tier0':
            browser('tier0_ui', 'chromium')
        if regular:
            browser('checkout', '--smoke')
        if phase in ('checkout', 'release', 'published'):
            flags = ['--live'] if live else []
            browser('checkout', '--combined', *flags)
        if phase == 'published':
            env['QA_OUT'] = str(out)
            run('published/compare.py')
    if phase in ('push', 'sources', 'release'):
        run('sources/sources.py')
        run('sources/new_routes.py')
        run('sources/vanguard.py')
        run('sources/mortgages.py')
    if phase == 'release':
        from freshness import verified, read, META, inventory
        from datetime import date
        meta=read(META)
        inventory(meta)
        receipts=Path(env.get('RA_RECEIPTS',ROOT/'reports/receipts.json'))
        if not receipts.is_file():
            raise SystemExit('Нет дат сверки рабочих данных. См. scripts/study.md и RA_RECEIPTS')
        verified(meta,json.loads(receipts.read_text()),date.today())
        run('release/package.py')
    report(out, phase, passed)
    print(f'\nPassed: {phase}. Reports: {out}')


source_file=out/'sources.json'
checks_sources=phase in ('push','sources','release')
def last_sources(path):
    try:
        return json.loads(path.read_text())
    except (OSError,ValueError):
        return {}

baseline=last_sources(source_file) if checks_sources else {}
stamp=source_file.stat().st_mtime_ns if source_file.exists() else None
status = {'phase': phase, 'status': 'incomplete'}
try:
    verify()
    status['status'] = 'passed'
except BaseException as exc:
    policy = isinstance(exc, subprocess.CalledProcessError) and any(
        str(x).endswith('brochure.cjs') for x in exc.cmd) and (out / 'brochure.json').exists()
    status['status'] = 'stopped-on-brochure-regression' if policy else 'technical-failure'
    status['error'] = str(exc)
    raise
finally:
    status['passed'] = sorted(passed)
    fresh=checks_sources and source_file.exists() and source_file.stat().st_mtime_ns!=stamp
    events=watch(baseline if fresh else {},last_sources(source_file) if fresh else {},status['status']!='passed')
    (out/'research-events.json').write_text(json.dumps(events,ensure_ascii=False,indent=2)+'\n')
    if events:
        print('Сигналы для проверки источников и тестов',len(events),out/'research-events.json')
    (out / 'technical.json').write_text(json.dumps(status, ensure_ascii=False, indent=2)+'\n')

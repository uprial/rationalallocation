"""Schedule each suite once. Local runs cannot accidentally target production."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
from build import build, ROOT

TESTS = ROOT / 'tests'
PHASES = ('logic', 'change', 'tier0', 'checkout', 'browser', 'sources', 'release', 'published')
parser = argparse.ArgumentParser()
parser.add_argument('phase', choices=PHASES)
phase = parser.parse_args().phase
live = phase == 'published'
env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
out = Path(env.get('QA_OUT') or ROOT / 'reports' / phase).resolve()
out.mkdir(parents=True, exist_ok=True)
env['QA_OUT'] = str(out)
env.pop('RA_FIXTURE', None)
if live:
    env['SITE'] = env.get('SITE', 'https://rationalallocation.com/').rstrip('/') + '/'
else:
    env.pop('SITE', None)


def run(script, *args):
    print(f"\n== {script} {' '.join(args)} ==", flush=True)
    prefix = ['node'] if script.endswith('.cjs') else [sys.executable, '-Bu']
    # Fail explicitly instead of leaving a hung browser running indefinitely.
    timeout = int(env.get('RA_SUITE_TIMEOUT', '900'))
    try:
        subprocess.run([*prefix, str(TESTS / script), *args], env=env, cwd=out, check=True, timeout=timeout)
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


build()  # Includes the independent Tier 0 checks.
if live:
    run('published/verify_live.py')
if phase in ('logic', 'change', 'release'):
    run('change/all.cjs')
    run('change/data.py')
if phase in ('change', 'tier0', 'browser', 'checkout', 'release', 'published'):
    if not shutil.which('chromium'):
        raise RuntimeError('Chromium is required. Install it or run the smaller npm run test:logic suite.')
    if phase in ('change', 'release', 'published'):
        for name in ('audit_ui', 'journey', 'original_ui'):
            browser(name)
    if phase in ('browser', 'release', 'published'):
        for engine in engines():
            browser('tier0_ui', engine)
            browser('browser', engine)
        browser('webtest', *([env['SITE']] if live else []))
    if phase in ('change', 'tier0'):
        browser('tier0_ui', 'chromium')
    if phase == 'change':
        browser('checkout', '--smoke')
    if phase in ('checkout', 'release', 'published'):
        flags = ['--live'] if live else []
        browser('checkout', *flags)
        browser('checkout', '--regions', *flags)
if phase in ('sources', 'release'):
    run('sources/sources.py')
    run('sources/vanguard.py')
if phase == 'release':
    run('release/package.py')
print(f'\nPassed: {phase}. Reports: {out}')

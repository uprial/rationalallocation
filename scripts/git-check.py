"""Verify the staged snapshot or an outgoing commit before writing it to a remote."""
from pathlib import Path
import os
import subprocess
import sys
import tempfile
from inventory import check_sources

root = Path(__file__).resolve().parent.parent
hook = sys.argv[1]
env = dict(os.environ, RA_FAILURES=str(root / 'tests/fixtures/country-regressions.json'))
for key in ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE', 'SITE', 'QA_OUT'):
    env.pop(key, None)
commits = [None] if hook == 'pre-commit' else [line.split()[1] for line in sys.stdin if line.strip()]
for commit in dict.fromkeys(commits):
    if commit and not commit.strip('0'):
        continue
    check_sources(root, commit)
    with tempfile.TemporaryDirectory() as folder:
        here = Path(folder)
        if commit:
            archive = subprocess.check_output(['git', 'archive', '--format=tar', commit], cwd=root)
            subprocess.run(['tar', '-xf', '-', '-C', folder], input=archive, check=True)
        else:
            subprocess.run(['git', 'checkout-index', '--all', '--prefix=' + folder + '/'], cwd=root, check=True)
        if not (here / 'scripts/check.py').is_file():
            raise RuntimeError('Missing test entry point in staged project')
        gate = here / 'workflow/gate.py'
        if gate.is_file():
            base = commit+'^' if commit else 'HEAD'
            subprocess.run([sys.executable, '-B', str(gate), str(root), base, *([commit] if commit else [])],
                           cwd=here, env=env, check=True)
        same_lock = (here / 'package-lock.json').read_bytes() == (root / 'package-lock.json').read_bytes()
        if not commit and same_lock and (root / 'node_modules').is_dir():
            (here / 'node_modules').symlink_to(root / 'node_modules', target_is_directory=True)
        else:
            subprocess.run(['npm', 'ci', '--ignore-scripts', '--no-audit', '--no-fund'], cwd=here, env=env, check=True)
        phase = 'push' if commit else 'change'
        env.update(RA_COMPARISON_REPO=str(root), RA_COMPARISON_REF=commit+'^' if commit else 'HEAD',
                   QA_OUT=str(root / 'reports' / hook))
        subprocess.run([sys.executable, 'scripts/check.py', phase], cwd=here, env=env, check=True)

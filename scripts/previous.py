"""Rebuild the comparison revision with its own code, without changing the worktree."""
from contextlib import contextmanager
from pathlib import Path
import subprocess
import sys
import tempfile


@contextmanager
def previous(root, env):
    repo = Path(env.get('RA_COMPARISON_REPO', root))

    def git(*args):
        return subprocess.check_output(['git', *args], cwd=repo, stderr=subprocess.DEVNULL)

    if not (repo / '.git').exists():
        yield
        return
    base = env.get('RA_COMPARISON_REF')
    if not base:
        base = 'HEAD' if git('status', '--porcelain', '--', 'src', 'scripts', 'data', 'tests') else 'HEAD^'
    try:
        sha = git('rev-parse', '--verify', base + '^{commit}').decode().strip()
    except subprocess.CalledProcessError:
        if env.get('RA_COMPARISON_REF'):
            raise
        yield
        return
    with tempfile.TemporaryDirectory() as folder:
        old = Path(folder)
        subprocess.run(['tar', '-xf', '-', '-C', folder], input=git('archive', '--format=tar', sha), check=True)
        if (old / 'package-lock.json').read_bytes() == (root / 'package-lock.json').read_bytes():
            (old / 'node_modules').symlink_to(root / 'node_modules', target_is_directory=True)
        else:
            subprocess.run(['npm', 'ci', '--ignore-scripts', '--no-audit', '--no-fund'], cwd=old, check=True)
        subprocess.run([sys.executable, '-B', 'scripts/build.py'], cwd=old, check=True, stdout=subprocess.DEVNULL)
        env.update(RA_PREVIOUS_DIST=str(old / 'dist'), RA_PREVIOUS_COMMIT=sha[:12])
        try:
            yield
        finally:
            env.pop('RA_PREVIOUS_DIST')
            env.pop('RA_PREVIOUS_COMMIT')

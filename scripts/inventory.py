"""Inspect Git's index or a specific tree, independent of ignored files on disk."""
from pathlib import Path
import subprocess


def check_sources(root, commit=None):
    command = ['ls-tree', '-r', '-z', '--name-only', commit] if commit else ['ls-files', '-z']
    names = subprocess.check_output(['git', *command], cwd=root).decode().split('\0')
    excluded = {'dist', 'build', 'node_modules', 'reports', '.venv', '__pycache__', '.openai', 'screens', 'test-output'}
    for item in filter(None, names):
        path = Path(item)
        if (excluded.intersection(path.parts)
                or path.suffix.lower() in {'.pdf', '.zip', '.tgz', '.pyc', '.sqlite', '.log'}
                or path.name in {'fonts.js', 'icons.js', 'pdf-lib.js', '.env', '.npmrc'}
                or path.name.startswith('.env.')):
            raise ValueError(f'Unexpected file in Git: {item}')

"""Reject release output in the source tree, and non-public files in the release."""
from pathlib import Path
import json
import subprocess

BASE = Path(__file__).resolve().parents[2]
scripts = set(json.loads((BASE / 'src/templates/entries.json').read_text())['scripts'])
allowed = scripts | {
    'index.html', 'style.css', 'brochure.html', 'brochure.css', 'brochure.js',
    'trakai.jpg', 'rial-v020.png', 'rial-v020p.png', 'mark.svg', 'manrope.ttf',
    'OFL.txt', 'unicode-license.txt', 'lucide-license.txt', 'jspdf-license.txt',
    'fonts.js', 'pdf-lib.js',
}
paths = list((BASE / 'dist').iterdir())
assert {p.name for p in paths} == allowed
assert all(p.is_file() and not p.is_symlink() and p.stat().st_size for p in paths)
if (BASE / '.git').exists():
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=BASE).decode().split('\0')
    for item in filter(None, tracked):
        path = Path(item)
        assert not set(path.parts) & {'dist', 'build', 'node_modules', 'reports', '.venv', '__pycache__', '.openai'}, item
        assert path.suffix not in {'.pdf', '.zip', '.tgz', '.pyc', '.sqlite', '.log'}, item
        assert path.name not in {'fonts.js', 'icons.js', 'pdf-lib.js', '.env', '.npmrc'}, item
print('Static release and Git file inventories OK')

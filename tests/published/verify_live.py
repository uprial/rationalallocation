"""Compare every public file with a second build and the actual HTTP response."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import os
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from build import assemble, inventory, ENTRIES


def compare(path, other, label):
    local = path.read_bytes()
    if local != other:
        raise ValueError(f'{path.name}: {label} differs, SHA-256 {sha256(local).hexdigest()} vs {sha256(other).hexdigest()}')


def verify_retired(base):
    # The old URLs must not continue serving posters with the removed contacts.
    for name in ('trakai.jpg', 'rial-v020.png', 'rial-v020p.png'):
        status = subprocess.check_output(['curl', '-sSL', '--max-time', '20', '--output', os.devnull,
                                          '--write-out', '%{http_code}', base + name], text=True)
        if status not in ('404', '410'):
            raise ValueError(f'{base}{name}: expected HTTP 404 or 410, got {status}')
        print(name, status, 'OK')


def verify(folder):
    files = inventory(folder)
    with tempfile.TemporaryDirectory() as work:
        stage = Path(work)
        assemble(stage)
        for path in files:
            compare(path, (stage / path.name).read_bytes(), 'second build')
    print(f'Identical builds: {len(files)} files', flush=True)
    base = os.environ.get('SITE', ENTRIES['origin']).rstrip('/') + '/'

    def fetch(path):
        url = base + ('' if path.name == 'index.html' else path.name)
        response = subprocess.check_output(['curl', '-fsSL', '--max-time', '20', '--compressed',
                                            '--write-out', '\n%{url_effective}', url])
        body, effective = response.rsplit(b'\n', 1)
        if path.suffix == '.html' and base == ENTRIES['origin']:
            # R70. On Sites the physical file brochure.html redirects to /brochure.
            canonical = re.findall(rb'<link rel="canonical" href="([^"]+)">', body)
            if canonical != [effective] or not effective.startswith(base.encode()):
                raise ValueError(f'{path.name}: canonical {canonical} differs from {effective}')
        compare(path, body, url)
        return path.name, len(body)

    with ThreadPoolExecutor(5) as pool:
        for name, size in pool.map(fetch, files):
            print(name, size, 'OK')
    verify_retired(base)
    print(f'Identical to {base}: {len(files)} files')


if __name__ == '__main__':
    verify(ROOT / 'dist')

"""Assemble the static site without network calls. Only dist/ is deployable."""
from base64 import b64encode
from io import BytesIO
from pathlib import Path
import json
import re
import shutil
import subprocess
import tempfile

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'assets'
MODULES = ROOT / 'node_modules'
DATA = ROOT / 'data'
SRC = ROOT / 'src'
OUTPUT = ROOT / 'dist'
ENTRIES = json.loads((SRC / 'templates/entries.json').read_text(encoding='utf-8'))
PUBLIC = set(ENTRIES['scripts']) | {
    'index.html', 'style.css', 'brochure.html', 'brochure.css', 'brochure.js',
    'mark.svg', 'manrope.ttf',
    'OFL.txt', 'unicode-license.txt', 'lucide-license.txt', 'jspdf-license.txt',
    'fonts.js', 'pdf-lib.js',
}


def inventory(folder):
    """Only nonempty, regular public files. An incomplete build must never pass comparison."""
    if folder.is_symlink() or not folder.is_dir():
        raise ValueError(f'Expected a local directory: {folder}')
    files = {path.name: path for path in folder.iterdir()}
    missing, extra = PUBLIC - files.keys(), files.keys() - PUBLIC
    invalid = [name for name, path in files.items()
               if path.is_symlink() or not path.is_file() or not path.stat().st_size]
    if missing or extra or invalid:
        raise ValueError(f'{folder}: missing={sorted(missing)}, extra={sorted(extra)}, invalid={sorted(invalid)}')
    return [files[name] for name in sorted(files)]


def include(match):
    name = match.group(1)
    if name == 'origin':
        return ENTRIES['origin']
    if name == 'scripts':
        return '\n'.join(f'<script src="{file}" defer></script>' for file in ENTRIES['scripts'])
    path = (DATA / name).resolve()
    if not path.is_relative_to(DATA):
        raise ValueError(f'Invalid template input {name}')
    payload = path.read_text(encoding='utf-8').rstrip('\n')
    if path.suffix == '.json':
        data = json.loads(payload)
        if name == 'sources/index.json':
            data.pop('archive', None)
            return json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    return payload


def pdf_fonts():
    # Keep the original OpenType metadata deterministic, independent of the build clock.
    result = {}
    for weight, modified in [(400, 3880728997), (800, 3880728998)]:
        with TTFont(ASSETS / 'fonts/manrope.ttf', recalcTimestamp=False) as font:
            instantiateVariableFont(font, {'wght': weight}, inplace=True)
            font['head'].modified = modified
            stream = BytesIO()
            font.save(stream)
            result[str(weight)] = b64encode(stream.getvalue()).decode('ascii')
    return 'window.pdfFonts=' + json.dumps(result) + ';'


def icons():
    selected = {}
    for name in ENTRIES['icons']:
        path = MODULES / 'lucide-static/icons' / (name + '.svg')
        svg = path.read_text(encoding='utf-8')
        selected[name] = re.search(r'<svg\b[^>]*>(.*?)</svg>', svg, re.S)[1].strip()
    return 'const icons=' + json.dumps(selected) + ';'


def assemble(target):
    files = {
        ASSETS / 'mark.svg': 'mark.svg',
        ASSETS / 'fonts/manrope.ttf': 'manrope.ttf',
        MODULES / 'jspdf/dist/jspdf.umd.min.js': 'pdf-lib.js',
        MODULES / 'jspdf/LICENSE': 'jspdf-license.txt',
        MODULES / 'lucide-static/LICENSE': 'lucide-license.txt',
    }
    for folder in (SRC / 'ui', ASSETS / 'licenses'):
        for path in folder.iterdir():
            if path.name in PUBLIC:
                files[path] = path.name
    for origin, name in files.items():
        shutil.copyfile(origin, target / name)
    for folder in (SRC / 'templates', SRC / 'engine'):
        for path in folder.glob('*.in'):
            source = path.read_text(encoding='utf-8')
            built = re.sub(r'\{\{([a-z0-9._/-]+)\}\}', include, source)
            (target / path.stem).write_text(built, encoding='utf-8', newline='\n')
    (target / 'icons.js').write_text(icons(), encoding='utf-8')
    (target / 'fonts.js').write_text(pdf_fonts(), encoding='utf-8')
    inventory(target)


def build():
    if OUTPUT.is_symlink():
        raise ValueError('dist must be a local directory')
    OUTPUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.build-', dir=ROOT) as folder:
        stage = Path(folder)
        assemble(stage)
        extra = {p.name for p in OUTPUT.iterdir()} - {p.name for p in stage.iterdir()}
        # Only retire outputs that exactly match the old bundled assets.
        for name in extra.copy():
            original = ASSETS / 'rial' / name
            if (name in {'trakai.jpg', 'rial-v020.png', 'rial-v020p.png'} and original.is_file()
                    and not (OUTPUT / name).is_symlink()
                    and (OUTPUT / name).is_file() and (OUTPUT / name).read_bytes() == original.read_bytes()):
                (OUTPUT / name).unlink()
                extra.remove(name)
        if extra:
            raise RuntimeError(f'Unexpected files in dist/. Move them before building: {sorted(extra)}')
        for path in stage.iterdir():
            path.replace(OUTPUT / path.name)
    subprocess.run(['node', 'tests/change/tier0.cjs'], cwd=ROOT, check=True)
    print(f'Built {len(list(OUTPUT.iterdir()))} files in dist/')


if __name__ == '__main__':
    build()

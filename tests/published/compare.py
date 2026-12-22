"""Compare observations from two fresh, separate runs of the browser suite."""
from hashlib import sha256
import json
from pathlib import Path
import fitz


def compare_cases(local, live, fields, count):
    def index(rows):
        result = {}
        for row in rows:
            key = tuple(row[name] for name in fields)
            if key in result:
                raise ValueError(f'Duplicate case: {key}')
            if not row.get('observed'):
                raise ValueError(f'No browser evidence: {key}')
            result[key] = row
        if len(result) != count:
            raise ValueError(f'Expected {count} cases, found {len(result)}')
        return result

    a, b = index(local), index(live)
    if a.keys() != b.keys():
        raise ValueError(f'Different profiles: {a.keys() ^ b.keys()}')
    for key, row in a.items():
        other = b[key]
        if row != other:
            changed = [k for k in row.keys() | other.keys() if row.get(k) != other.get(k)]
            left, right = row['observed'], other['observed']
            visible = [k for k in left.keys() | right.keys() if left.get(k) != right.get(k)]
            raise ValueError(f'{key}: changed {changed}, browser fields {visible}')


def pdf_pages(path):
    # PDF creation timestamps and random file IDs vary between downloads.
    with fitz.open(path) as doc:
        for page in doc:
            links = [(x['kind'], x.get('uri'), x.get('page'), tuple(x['from'])) for x in page.get_links()]
            pixels = page.get_pixmap()
            yield (page.get_text(), links, pixels.width, pixels.height, sha256(pixels.samples).digest())


def compare_reports(root):
    local, live = root / 'local', root / 'live'

    def read(folder, name):
        return json.loads((folder / (name + '.json')).read_text())

    original = read(local, 'reference-ui')
    if len(original) != 12 or original != read(live, 'reference-ui'):
        raise ValueError('Different Vanguard / Schwab reference profiles')
    for name, count in [('checkout', 362), ('regional-checkout', 166)]:
        compare_cases(read(local, name), read(live, name), ('c', 'p', 'mode', 'h'), count)
    web = read(local, 'web')
    compare_cases(web, read(live, 'web'), ('lang', 'index'), 60)
    downloads = [row for row in web if row['pages']]
    if len(downloads) != 28:
        raise ValueError('Expected 28 downloaded documents')
    for row in downloads:
        path = Path('screens') / f"{row['lang']}{row['index']}.pdf"
        pages = list(pdf_pages(local / path))
        if len(pages) != row['pages'] or pages != list(pdf_pages(live / path)):
            raise ValueError(f'{path}: different pages, text, links or rendering')
    print('Local = live: 12 reference profiles, 362 + 166 checks, 60 screen cases, 28 PDF exports')


if __name__ == '__main__':
    compare_reports(Path.cwd())

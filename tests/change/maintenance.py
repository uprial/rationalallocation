"""Only production inputs share a namespace. Reference snapshots remain independent."""
from collections import Counter
from pathlib import Path
import json
import re

root = Path(__file__).resolve().parents[2]


def inspect():
    from coverage_report import requirements
    requirements()
    data = root / 'data'
    sources = json.loads((data / 'sources/index.json').read_text())
    inputs = [p for p in (root / 'src').rglob('*') if p.suffix in ('.in', '.js')]
    js = '\n'.join(p.read_text() for p in inputs)
    texts = [p.read_text() for p in data.glob('*/*') if p.suffix in ('.json', '.js')
             and p.parent.name not in ('sources', 'research', 'rial')]
    production = js + '\n' + '\n'.join(texts)
    # top-level definitions only. The JavaScript VM separately checks the shared lexical scope.
    symbols = Counter(re.findall(r'\b[a-zA-Z_$][\w$]*', production))
    names = re.findall(r'^(?:function|const|let) (\w+)', js, re.M)
    unused = [k for k in names if symbols[k] == 1]
    assert not unused, ('Unused module definitions', unused)
    entries = json.loads((root / 'src/templates/entries.json').read_text())
    for name in entries['icons']:
        assert f"'{name}'" in js or f'"{name}"' in js, ('Unused icon', name)
    for category in ('scripts', 'icons'):
        assert len(entries[category]) == len(set(entries[category])), category
    # ISO groups, provider directories and strategy lists must come from the authoritative data.
    for pattern in (r'\b(?:AT BE BG|BG LT HR|DE LU AT) ', r"['\"]VWCE['\"]\s*,\s*['\"]VWCE_AS['\"]"):
        assert not re.search(pattern, js), 'Embedded directory '+pattern
    urls = [v for group in sources.values() for v in group.values() if not v.startswith('$')]
    assert len(set(urls)) == len(urls)
    assert not set(urls).intersection(re.findall(r'https://[^"\s\']+', '\n'.join(texts)))
    assert not re.search(r'document\.querySelector|\$\(', (root / 'src/ui/export.js').read_text().split('function makePlan(){')[1])
    # Dynamic broker symbols have their own external checks. Other unreferenced evidence
    # must be archived or explicitly classified, never silently copied or discarded.
    tests = '\n'.join(p.read_text() for p in (root / 'tests/sources').glob('*.py'))
    references = production + tests + str([v for group in sources.values() for v in group.values() if v.startswith('$')])
    archive = sources.pop('archive')
    unused_sources = {f'{book}.{k}' for book, group in sources.items() for k in group
                      if k not in references and not re.match(r'^(?:ly(?:LT)?|etm|HL|SCH|STK|HAPI|stake|wallSCH)[A-Z]', k)}
    assert not unused_sources, ('Review unreferenced keys', sorted(unused_sources))
    assert all(url not in production for url in archive.values())
    return dict(unique_urls=len(urls), aliases=sum(map(len, sources.values())) + len(archive) - len(urls),
                source_only=sorted(archive), duplicates=0, unused_definitions=unused)

"""The diagram is a source file. Reject unrepresented folders or dangling references."""
from pathlib import Path
from xml.etree import ElementTree

root = Path(__file__).resolve().parents[2]
svg = root/'docs/structure.svg'
tree = ElementTree.parse(svg)
paths = [p for node in tree.iter() for p in node.get('data-paths','').split()]
assert paths and len(paths)==len(set(paths))
for name in paths:
    target=(root/name).resolve()
    assert target.is_relative_to(root) and target.exists(), name
def covered(folder):
    return {p.relative_to(root).as_posix() for p in (root/folder).iterdir()
            if p.name!='__pycache__' and (p.is_dir() or folder=='requirements' and p.name!='README.md')}
for folder in ('requirements','tests','src','data'):
    actual=covered(folder)
    shown={p for p in paths if p.startswith(folder+'/')}
    assert actual==shown,(folder,actual^shown)
assert '](docs/structure.svg)' in (root/'README.md').read_text()
assert 'docs/structure.svg' in (root/'AGENTS.md').read_text()
assert 'schedule:' not in (root/'.github/workflows/sources.yml').read_text()
study=(root/'scripts/study.md').read_text()
assert 'ежедневно в 17' in study and 'по понедельникам в 11' in study
assert 'первого числа месяца' not in study
print('Карта проекта и периодичность проверок согласованы')

"""Check the exact public inventory and, in a Git checkout, the staged source files."""
from pathlib import Path
import sys

BASE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(BASE / 'scripts'))
from build import inventory
from inventory import check_sources

inventory(BASE / 'dist')
if (BASE / '.git').exists():
    check_sources(BASE)
print('Static release inventory OK')

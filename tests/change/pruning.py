"""Rebuild from the complete inventory and replay prior synthetic inputs, offline."""
from pathlib import Path
import tempfile, subprocess, sys
here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'scripts'))
from build import assemble
with tempfile.TemporaryDirectory() as folder:
    assemble(Path(folder),full=True)
    subprocess.run(['node',str(here/'pruning.cjs'),folder],check=True)

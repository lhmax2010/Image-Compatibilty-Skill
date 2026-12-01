"""Exercise write_json with a >1.2 GB compact manifest and packed symbol rows."""
import base64
import random
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from compat.core import write_json
from compat.packed_rows import PackedRows
rng = random.Random(42)
data = base64.b64encode(rng.randbytes(48*1024)).decode()
exports = PackedRows([dict(name=f'x{i:04d}',type='FUNC',binding='GLOBAL',visibility='DEFAULT',
                           annotation='x'*500) for i in range(2000)])
manifest = {'schema_version':'1.2','elf_objects':[
    {'path':f'/{i}', 'exports':exports,'synthetic_payload':data} for i in range(1120)]}
path = Path(sys.argv[1]).resolve()
workspace = Path(__file__).resolve().parents[4]
if not path.is_relative_to(workspace) or path.exists() or not path.name.endswith('.json.gz'):
    raise SystemExit('Choose a new .json.gz path inside the workspace')
print(write_json(path, manifest, compact=True))

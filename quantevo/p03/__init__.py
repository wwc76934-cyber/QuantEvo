"""P03. P02 is preserved as an immutable historical control."""
from pathlib import Path
import hashlib, json

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / '.lab/p03'
OUT = ROOT / 'experiments/p03'
HERE = Path(__file__).parent

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def read(p):
    return json.loads(p.read_text('utf8'))

def save(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False)+'\n','utf8')

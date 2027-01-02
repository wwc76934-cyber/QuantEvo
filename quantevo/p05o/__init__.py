"""P05-O isolated study."""
from quantevo.p05i import LAB as OLD, OUT as PREV, read,save,fingerprint,digest
LAB=OLD.parent/'p05o'
OUT=PREV.parent/'p05o'
DESIGN=read(OUT/'design.json')
CAP=DESIGN['cap']/1e6


def activate():
    import sys
    from quantevo import p05k,p05l
    if any(k.startswith(('quantevo.p05k.','quantevo.p05l.')) for k in sys.modules):
        raise RuntimeError('Start a new O process')
    for mod in (p05k,p05l):
        mod.LAB,mod.OUT,mod.CAP=LAB,OUT,CAP
    p05k.RUNS=LAB/'runs'
    p05k.DB=LAB/'ledger/shared.sqlite3'
    LAB.mkdir(parents=True,exist_ok=True)

"""Separate opt-in study on the Pi workbench."""
from quantevo.p05i import LAB as OLD,OUT as PREV,read,save,fingerprint,digest
LAB=OLD.parent/'p05n'
OUT=PREV.parent/'p05n'
CAP=8
DESIGN=read(OUT/'design.json')


def activate():
    import sys
    from quantevo import p05k,p05l
    if any(m.startswith(('quantevo.p05k.', 'quantevo.p05l.')) for m in sys.modules):
        raise RuntimeError('Use a fresh study process')
    for base in (p05k,p05l):
        base.LAB,base.OUT,base.CAP=LAB,OUT,CAP
    p05k.RUNS=LAB/'runs'
    p05k.DB=LAB/'ledger/shared.sqlite3'
    LAB.mkdir(exist_ok=True,parents=True)

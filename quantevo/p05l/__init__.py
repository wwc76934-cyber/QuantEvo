"""Dedicated process namespace. Never share historical reader caches or tickets."""
from quantevo.p05i import ROOT, PANEL, LAB as I, OUT as PRIOR, digest, read, save, fingerprint
LAB = I.parent/'p05l'
OUT = PRIOR.parent/'p05l'
CAP = 10


def activate():
    import sys
    from quantevo import p05k
    if any(m.startswith('quantevo.p05k.') and m!='quantevo.p05k.preflight' for m in sys.modules):
        raise RuntimeError('start a fresh CLI for the L ledger')
    p05k.LAB, p05k.OUT, p05k.CAP = LAB, OUT, CAP
    p05k.RUNS = LAB/'runs'
    p05k.DB = LAB/'ledger/shared.sqlite3'
    LAB.mkdir(exist_ok=True, parents=True)

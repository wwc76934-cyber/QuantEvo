"""Dedicated process for M. Keep old studies and their authorizations isolated."""
from quantevo.p05i import ROOT, LAB as I, OUT as PRIOR, read, save, digest, fingerprint

LAB = I.parent / 'p05m'
OUT = PRIOR.parent / 'p05m'
CAP = 8


def activate():
    import sys
    from quantevo import p05k, p05l
    if any(m.startswith(('quantevo.p05k.', 'quantevo.p05l.')) for m in sys.modules):
        raise RuntimeError('Use a fresh process for P05-M')
    for base in (p05k, p05l):
        base.LAB, base.OUT, base.CAP = LAB, OUT, CAP
    p05k.RUNS = LAB/'runs'
    p05k.DB = LAB/'ledger/shared.sqlite3'
    LAB.mkdir(exist_ok=True, parents=True)

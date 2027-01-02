"""Intervene on field choice and historical membership only. No replacement signal."""
import numpy as np
from quantevo.p05i.finalize import publish
from .isolation import execute,panel
from . import LAB,OUT,digest


def run():
    log={}
    for arm in ('k','l'):
        p=LAB/f'runs/k-amount-{arm}/receipts/exp1.py'
        code=p.read_text('utf8')
        d=panel()
        d['in_csi500'][-20:]=1
        d['tradable'][-20:]=1
        base=execute(code,d)[-1]
        row=dict(source=digest(p),finite=int(np.isfinite(base).sum()))
        for field in ('turn','amount','in_csi500'):
            perturbed={k:v.copy() for k,v in d.items()}
            perturbed[field][-4]*=0 if field=='in_csi500' else 2
            y=execute(code,perturbed)[-1]
            row[field]=dict(changed=int((~np.isclose(base,y,equal_nan=True)).sum()),
                dropped=int((np.isfinite(base)&~np.isfinite(y)).sum()))
        log[arm]=row
        print(arm,row,flush=True)
    publish(OUT/'amount_checks.json',log)


if __name__=='__main__':run()

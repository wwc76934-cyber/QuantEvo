"""Only synthetic inputs. The candidate never executes in the controller."""
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

from quantevo.p05b.research_service import run_isolated_factor_worker
from quantevo.p05k.preflight import sample, static
from . import LAB


def panel():
    LAB.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=LAB) as folder:
        p = Path(folder)/'x.npz'
        sample(p)
        with np.load(p) as data:
            return {k:data[k].astype(float) for k in data.files if k not in ('dates','codes')}


def execute(source, data, columns=None):
    error = static(source)
    if error:
        raise ValueError(error)
    rows, cols = data['amount'].shape
    codes = columns if columns is not None else [f'S{i}' for i in range(cols)]
    dates = pd.bdate_range('2014-01-01',periods=rows)
    with tempfile.TemporaryDirectory(dir=LAB) as folder:
        p = Path(folder)/'x.npz'
        np.savez(p,dates=dates.values,codes=codes,**data)
        return run_isolated_factor_worker(source.encode(),p,dates,codes,timeout_s=15,
            compact_worker=True,diagnose_timeout=True).to_numpy()


def agrees(a,b,tol=1e-9):
    return a.shape==b.shape and bool(np.allclose(a,b,equal_nan=True,rtol=tol,atol=tol))


def probes(source, primary=None, warmup=0, *, fixture=None):
    """Perturb the current day only. Earlier inactive history can legitimately be used."""
    d = panel() if fixture is None else fixture
    d['in_csi500'][-1,:10] = 0
    d['tradable'][-1,10:15] = 0
    active = (d['in_csi500']==1)&(d['tradable']==1)
    checks = {}
    try:
        y = execute(source,d)
        if not np.isfinite(y[-1,active[-1]]).any():
            raise ValueError('no active synthetic output on dense test day; check axis and history')
        if warmup:checks['warmup'] = not np.isfinite(y[:warmup]).any()
        checks['output_membership'] = not np.isfinite(y[~active]).any()
        altered = {k:v.copy() for k,v in d.items()}
        for k,v in altered.items():
            if k not in ('in_csi500','tradable','industry_id'):
                v[-1,~active[-1]] *= 17
        checks['inactive'] = agrees(y[-1,active[-1]],execute(source,altered)[-1,active[-1]])
        extra = {k:np.column_stack((v,v[:,2])) for k,v in d.items()}
        extra['in_csi500'][:,-1] = 0
        checks['extra'] = agrees(y[active],execute(source,extra)[:,:-1][active])
        shuffled = {k:v[:,::-1] for k,v in d.items()}
        checks['order'] = agrees(y,execute(source,shuffled,[f'S{i}' for i in reversed(range(y.shape[1]))])[:,::-1])
        checks['future'] = agrees(y[:276],execute(source,{k:v[:276] for k,v in d.items()}))
        if primary:
            x = execute(primary,d)
            checks['joint_sample'] = bool(np.array_equal(np.isfinite(x),np.isfinite(y)))
            checks['distinct'] = not (agrees(y,x) or agrees(y,-x))
            a,b = (pd.DataFrame(z).rank(axis=1) for z in (x,y))
            checks['not_rank_flip'] = not agrees((a+b).to_numpy(),a.where(a.isna(),1).mul(a.count(axis=1)+1,axis=0).to_numpy())
    except ValueError as exc:
        return dict(checks=checks,error=str(exc)[:230])
    bad = [k for k,v in checks.items() if not v]
    return dict(checks=checks,error=('synthetic method mismatch: '+', '.join(bad)) if bad else '')

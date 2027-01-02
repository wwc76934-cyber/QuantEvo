"""Repeat J's descriptive exposure audit on both submitted H1 studies, after submission only."""
from pathlib import Path
import tempfile,secrets
import numpy as np
from quantevo.p05i.replicate import check
from quantevo.p05i.audit import require
from quantevo.p05i.control import signal_fp,sample_fp
from quantevo.p05h.speed import init
from quantevo.p05i.finalize import publish
from . import LAB,OUT,RUNS
from .pilot import config


def profile(service,root):
    s,b,errors=check(root)
    require(not errors and service.panel_sha256==s['panel_sha256'],'snapshot or submission')
    def signal(role):
        eid=b['roles'][role]
        t=next(x for x in s['tools'] if x['experiment']==eid)
        frame=service.worker((root/f'receipts/{eid}.py').read_bytes(),service.full_npz,service.dates,service.codes)
        require(signal_fp(frame,service.active_mask)==t['signal_fp'] and sample_fp(frame,service.active_mask)==t['mask'],'drift')
        return frame.where(service.active_mask)
    y=signal('main')
    z=signal('challenge')
    c=service.close_p
    x=(c/c.shift(5)-1).where(y.notna())
    require(x.notna().equals(y.notna()) and x.notna().equals(z.notna()),'missingness')
    dx=x.sub(x.mean(axis=1),axis=0)
    dy=y.sub(y.mean(axis=1),axis=0)
    fitted=dx.mul((dx*dy).sum(axis=1)/dx.pow(2).sum(axis=1),axis=0)
    dates=((y.notna() & np.isfinite(service.fwd5)).sum(axis=1)>=30).loc['2010':'2025']
    dates=dates.index[dates]
    sim=y.loc[dates].rank(axis=1).corrwith(z.loc[dates].rank(axis=1),axis=1)
    r2=(fitted.pow(2).sum(axis=1)/dy.pow(2).sum(axis=1)).loc[dates]
    require(sim.notna().all() and r2.notna().all() and len(dates)==b['metrics'][b['roles']['main']]['days'],'coverage')
    return dict(package=s['submitted']['package'],days=len(dates),mean_rank_similarity=float(sim.mean()),
                mean_signal_r2=float(r2.mean()),p95_signal_r2=float(r2.quantile(.95)),
                max_residual_difference=float((dy-fitted-z).abs().max().max()))


if __name__=='__main__':
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        svc=init(secrets.token_bytes(32),Path(tmp),config(),check(RUNS/'k-h1-j')[0])
        result={k:profile(svc,RUNS/('k-'+k)) for k in ('h1-j','h1-e1')}
        publish(OUT/'exposure.json',result)
        print(result)

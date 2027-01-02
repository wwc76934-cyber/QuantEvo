"""Local source audit only. No workflow decisions or model input use these values."""
import secrets
import tempfile
from pathlib import Path
import numpy as np
from quantevo.p05h.speed import init
from quantevo.p05i.finalize import publish
from quantevo.p05i.audit import require
from quantevo.p05i.control import sample_fp,signal_fp
from . import read,LAB,RUNS,OUT
from .pilot import config


def audit():
    root=RUNS/'j-jump'
    s=read(root/'state.json')
    with tempfile.TemporaryDirectory(dir=LAB) as tmp:
        svc=init(secrets.token_bytes(32),Path(tmp),config(),s)
        c=svc.close_p
        daily=(c/c.shift(1)-1).abs()
        y=-daily.rolling(20).max()/daily.rolling(20).sum()
        x=c/c.shift(5)-1
        valid=np.isfinite(y)&np.isfinite(x)&svc.active_mask
        valid.loc[valid.sum(axis=1)<30,:]=False
        y=y.where(valid)
        x=x.where(valid)
        first=next(t for t in s['tools'] if t['role']=='main')
        require(signal_fp(y,svc.active_mask)==first['signal_fp'] and sample_fp(y,svc.active_mask)==first['mask'],'audit drift')
        dx=x.sub(x.mean(axis=1),axis=0)
        dy=y.sub(y.mean(axis=1),axis=0)
        fitted=dx.mul((dx*dy).sum(axis=1)/dx.pow(2).sum(axis=1),axis=0)
        residual=dy-fitted
        dates=((valid & np.isfinite(svc.fwd5)).sum(axis=1)>=30).loc['2010':'2025']
        dates=dates.index[dates]
        similarity=y.loc[dates].rank(axis=1).corrwith(residual.loc[dates].rank(axis=1),axis=1)
        r2=(fitted.pow(2).sum(axis=1)/dy.pow(2).sum(axis=1)).loc[dates]
        require(similarity.notna().all() and r2.notna().all(),'missing diagnostic')
        summary=dict(usage='post-submission descriptive source audit only',days=len(dates),source=first['code'],
                     mean_daily_rank_similarity=float(similarity.mean()),mean_daily_cross_sectional_r2=float(r2.mean()),
                     daily_cross_sectional_r2_p95=float(r2.quantile(.95)))
        publish(OUT/'jump_diagnostic.json',summary)
        print(summary)


if __name__=='__main__':audit()

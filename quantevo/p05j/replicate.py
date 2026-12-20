"""Reference implementations written from sealed notes, outside the researcher process."""
import sys
import numpy as np
from quantevo.p05i.replicate import run
from . import RUNS,LAB


def reference(task,svc,signals):
    c=svc.close_p
    x=c/c.shift(5)-1
    if task=='jump':
        r=(c/c.shift()-1).abs()
        total=r.rolling(20).sum()
        y=-r.rolling(20).max()/total.where(total>0)
    elif task=='drawdown':
        y=c/c.rolling(60,min_periods=60).max()-1
    elif task=='downside':
        r=np.log(c/c.shift())
        v=r.rolling(20,min_periods=15).std(ddof=1)
        lower=r.clip(upper=0).pow(2).rolling(20,min_periods=15).mean()
        y=np.sqrt(lower)/v.where(v>0)
    else:
        raise ValueError('no reconstruction for this task')
    valid=svc.active_mask & np.isfinite(x) & np.isfinite(y)
    valid.loc[valid.sum(axis=1)<30,:]=False
    y=y.where(valid)
    x=x.where(valid)
    residual=y.copy()
    for idx in np.flatnonzero(valid.any(axis=1)):
        cols=valid.iloc[idx].to_numpy()
        xx=x.iloc[idx].to_numpy()[cols]
        yy=y.iloc[idx].to_numpy()[cols]
        design=np.column_stack((np.ones(len(xx)),xx))
        coef=np.linalg.lstsq(design,yy,rcond=None)[0]
        residual.iloc[idx,cols]=yy-design@coef
    stats={}
    for k,expected in (('main',y),('challenge',residual)):
        a=expected.to_numpy()
        b=signals[k].where(svc.active_mask).to_numpy()
        mask=np.isfinite(a)&np.isfinite(b)
        diff=int((np.isfinite(a)!=np.isfinite(b)).sum())
        stats[k]=dict(na_mismatch=diff,max_abs_diff=float(np.abs(a[mask]-b[mask]).max()),
                      agrees=not diff and bool(np.allclose(a[mask],b[mask],atol=1e-7,rtol=1e-7)))
    return stats


if __name__=='__main__':
    for task in sys.argv[1:]:run(task,runs=RUNS,lab=LAB,prefix='j-',reconstruct=reference)

"""Isolate rounding and rank effects versus the physical worker."""
from . import PANEL,LAB,OUT,save
import pandas as pd
import numpy as np


if __name__=='__main__':
    f=pd.read_parquet(LAB/'b25ee50d.parquet')
    p=pd.read_parquet(PANEL,columns=['date','instrument','turn','hfq_close','in_csi500'])
    def field(k):
        return p.pivot(index='date',columns='instrument',values=k).reindex_like(f)
    m=field('in_csi500')>0
    c=field('hfq_close')
    t=field('turn')
    results=dict(close=str(c.dtypes.iloc[0]),turn=str(t.dtypes.iloc[0]))
    for dtype in ['float32','float64']:
        for order in ['C','F']:
            def matrix(x):
                return pd.DataFrame(np.array(x,dtype=dtype,order=order),index=x.index,columns=x.columns)
            a=matrix(c)
            r=(a/a.shift(230)-1)-(a/a.shift(20)-1)
            b=matrix(t).rolling(60,min_periods=40).mean()
            h=(r.rank(axis=1,pct=True)*(1.5-b.rank(axis=1,pct=True))).rolling(20).mean().where(m)
            delta=(f-h).abs()
            diff=~np.isclose(h,f,equal_nan=True)
            results[dtype+order]=dict(cells=int(diff.sum()),days=int(diff.any(axis=1).sum()),
                symbols=int(diff.any(axis=0).sum()),max_abs=float(delta.max().max()),mask_mismatch=int((h.isna()!=f.isna()).to_numpy().sum()))
            print(results,flush=True)
            save(OUT/'precision.json',results)

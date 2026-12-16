"""Independent expression on the same pinned container stack."""
import numpy as np
import pandas as pd
from . import OUT,LAB,PANEL,save,read
from .slices import sha
from quantevo.p04d.runner_d import worker_p04d_long

CODE=b"""def compute(d):
 c=d['hfq_close']
 x=c.pct_change(230,fill_method=None)-c.pct_change(20,fill_method=None)
 q=d['turn'].rolling(window=60,min_periods=40).mean()
 p=x.rank(pct=True,axis='columns')
 discount=1.5-q.rank(pct=True,axis='columns')
 return (discount*p).rolling(window=20).mean().where(d['in_csi500'].eq(1))
"""


if __name__=='__main__':
    f=LAB/'b25ee50d.parquet'
    data=read(OUT/'long-replay.json')['b25ee50d']
    if sha(f)!=data['output'] or sha(PANEL)!=read(OUT/'finance-plan.json')['snapshot']:
        raise ValueError('drift')
    p=pd.read_parquet(PANEL,columns=['date','instrument',*data['fields']])
    x=worker_p04d_long(CODE,p,fields=data['fields'],snapshot=sha(PANEL))
    expected=pd.read_parquet(f)
    delta=(x-expected).abs()
    report=dict(max_abs=float(delta.max().max()),different=int((~np.isclose(x,expected,equal_nan=True)).sum()))
    for tag,expr in [('integer',b'(c/c.shift(230)-1)-(c/c.shift(20)-1)'),
                     ('float',b'(c/c.shift(230)-1.0)-(c/c.shift(20)-1.0)')]:
        compiled=CODE.replace(b'c.pct_change(230,fill_method=None)-c.pct_change(20,fill_method=None)',expr)
        z=worker_p04d_long(compiled,p,fields=data['fields'],snapshot=sha(PANEL))
        report[tag]=dict(max_abs=float((z-expected).abs().max().max()),
                         different=int((~np.isclose(z,expected,equal_nan=True)).sum()))
    print(report)
    save(OUT/'algebra.json',report)

"""Forensic replay, strictly offline. No participant code executes on the host."""
import numpy as np
import pandas as pd
from . import *
from quantevo.p05b.research_service import run_isolated_factor_worker


def panel(prefix):
    p,=(ROOT/'.lab/p05b/physical').glob(prefix+'*.npz')
    with np.load(p,allow_pickle=False) as z:
        dates=pd.to_datetime(z['dates'])
        ids=z['codes'].tolist()
        frame=pd.DataFrame(z['hfq_close'],index=dates,columns=ids)
    return (p,dates,ids),frame


def compare(a,b):
    x=a.loc[b.index,b.columns].to_numpy(float)
    y=b.to_numpy(float)
    na=int(np.count_nonzero(np.isfinite(x)!=np.isfinite(y)))
    delta=float(np.nanmax(np.abs(x-y)))
    return dict(max_abs_diff=delta,na_mismatch_cells=na,passed=na==0 and delta<=1e-6)


def replay():
    full,x=panel('143c9034')
    cut,y=panel('9f29bd63')
    excluded=x.loc[y.index,x.columns.difference(y.columns)]
    out=dict(shapes=[x.shape,y.shape],dtype=str(x.dtypes.iloc[0]),input=compare(x,y),
       date_prefix=x.index[:len(y)].equals(y.index),same_order=x.columns[x.columns.isin(y.columns)].equals(y.columns),
       extra_all_nan=bool(excluded.isna().all().all()),extra_width=excluded.shape[1])
    print(out,flush=True)
    # Isolate width and summation order without reading any future row.
    for k,f in [('wide',x.loc[y.index]),('reverse',y.iloc[:,::-1]),('pad',pd.concat([y,excluded],axis=1))]:
        def mean(c):return (-c.pct_change(5,fill_method='pad')).mean(axis=1)
        for dtype in ['float32','float64']:
            out[k+dtype]=float((mean(f.astype(dtype))-mean(y.astype(dtype))).abs().max())
    def run(code,args):
        return run_isolated_factor_worker(code,*args,compact_worker=True)
    for i in (6,7,10,11,'double','future'):
        code=(SHAM/'receipts'/f"exp{i if type(i)==int else 6}.py").read_bytes()
        if i=='double':code=code.replace(b'c = d["hfq_close"]',b'c = d["hfq_close"].astype(float)')
        if i=='future':code=b'def compute(d):\n    return d["hfq_close"].shift(-1)\n'
        result=compare(run(code,full),run(code,cut))
        out[str(i)]=result
        print(i,result,flush=True)
        save(OUT/'prefix.json',out)
    for i in range(1,5):
        p=B1/'receipts'/f'exp{i}.py'
        try:
            run(p.read_bytes(),full)
            error='completed'
        except ValueError as exc:
            error=str(exc)
        out['B1_'+str(i)]=dict(code=digest(p),diagnosis=error)
        print(i,error[:90],flush=True)
        save(OUT/'prefix.json',out)


if __name__=='__main__':replay()

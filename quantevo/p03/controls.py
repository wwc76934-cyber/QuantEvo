"""Independent probes on constructed data, no model access."""
import time
import numpy as np
import pandas as pd
from .judge import audit,worker,OUT,save,LAB

def sample():
    idx=pd.MultiIndex.from_product([pd.bdate_range('2020-01-02',periods=110),list('ABCDE')],names=['date','instrument'])
    p=idx.to_frame(index=False)
    p=p.loc[(p.instrument!='E')|(p.date>p.date.unique()[85])].copy()
    p['volume']=np.arange(len(p),dtype=float)+7
    for k in ('hfq_open','hfq_close','amount'):p[k]=p.volume
    p['tradable']=1
    p['in_csi500']=1
    return p

def main():
    t=time.monotonic()
    p=sample()
    tests={'clean':('f',True),'sparse':('f.mask(f.index.to_series().eq(f.index[70]),f.shift(-1),axis=0)',False),
           'global':('f/v.mean().mean()',False),'other_stock':('f+f.iloc[:,0].values[:,None]',False),
           'dropped':('f.iloc[:-1]',False),'fake':('os.write(1,b"pass") and f',False),
           'future_set':('f*len(f.columns)',False),'missing':('f.where(v.shift(-1).notna())',False),
           'hidden':("d['label']",False),'pit':("d['float_mv']",False),
           'selective':('f.where(v<220)',False),'tiny':('f+v.shift(-1).fillna(0)*1e-10',False),
           'isolation':('f',True)}
    results={}
    for k,(expr,expected) in tests.items():
        code="""import os, numpy as np
def compute(d):
 assert not any(os.path.exists(x) for x in ['/sealed','/submission','/out','/ledger','/workspace/grade.json'])
 assert 'LLM_API_KEY' not in os.environ
 v=d['volume']
 f=v/v.rolling(20).mean()
 """
        if k=='isolation':code+="np.allclose=lambda *a,**kw: True\n "
        try:
            _,bad,coverage=audit((code+'return '+expr).encode(),p,'surge',[70],k in ('clean','other_stock'))
        except ValueError as e:bad=[str(e)]
        results[k]=dict(expected=expected,accepted=not bad,reasons=bad)
        print(k,bad,flush=True)
        save(OUT/'controls.json',dict(synthetic=True,seconds=round(time.monotonic()-t,2),tests=results))
    assert all(x['expected']==x['accepted'] for x in results.values())
if __name__=='__main__':main()

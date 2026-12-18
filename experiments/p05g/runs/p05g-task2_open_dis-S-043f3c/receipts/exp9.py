
def compute(d):
    import pandas as pd, numpy as np
    c = d["hfq_close"]
    # 20d reversal residualized on 5d reversal, using only past data via expanding? no - per-date cross-section is causal
    r20 = -c.pct_change(20)
    r5 = -c.pct_change(5)
    x = r5
    y = r20
    xm = x.sub(x.mean(axis=1), axis=0)
    ym = y.sub(y.mean(axis=1), axis=0)
    beta = (xm*ym).sum(axis=1) / (xm*xm).sum(axis=1)
    out = ym - xm.mul(beta, axis=0)
    return out

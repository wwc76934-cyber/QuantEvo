"""V2: Soft causal volatility-regime blend on medium-term skip momentum.

w(t) = 1 - causal percentile rank of vol(t) within its trailing 252d history
       (fraction of PAST vol observations (t-252..t-1) that are <= vol(t)); in [0,1].
factor = mom * w.  Strictly trailing data only; no full-sample stats.
"""
import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    c = d["hfq_close"]
    mom = c.shift(20) / c.shift(120) - 1
    ret = c / c.shift(1) - 1
    r_m = ret.mean(axis=1)
    vol = r_m.rolling(252, min_periods=60).std()

    v = vol.to_numpy()
    n = len(v)
    w = np.full(n, np.nan)
    L, MINP = 252, 60
    for t in range(n):
        if not np.isfinite(v[t]):
            continue
        lo = max(0, t - L)
        past = v[lo:t]
        past = past[np.isfinite(past)]
        if past.size < MINP:
            continue
        w[t] = 1.0 - (past <= v[t]).mean()

    w = pd.Series(w, index=vol.index).reindex(mom.index)
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return mom.mul(w, axis=0).where(mask)

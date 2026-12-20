import numpy as np
import pandas as pd

def compute(d):
    amount = d["amount"].astype(float)
    close = d["hfq_close"].astype(float)
    in500 = d["in_csi500"].fillna(0) == 1
    trad = d["tradable"].fillna(0) == 1

    amt_pos = amount.where(amount > 0)
    amt_short = amt_pos.rolling(5, min_periods=5).mean()
    amt_long = amt_pos.rolling(60, min_periods=55).mean()
    share = amt_short / amt_long
    F = np.log(share.where(share > 0))

    ret = close.pct_change(fill_method=None)
    vol10 = ret.rolling(10, min_periods=10).std(ddof=1)

    mask = in500 & trad & np.isfinite(F) & np.isfinite(vol10)
    F = F.where(mask)
    # cross-sectional winsorize 1%/99%
    lo = F.quantile(0.01, axis=1)
    hi = F.quantile(0.99, axis=1)
    F = F.clip(lower=lo, upper=hi, axis=0)
    return F.astype("float64")

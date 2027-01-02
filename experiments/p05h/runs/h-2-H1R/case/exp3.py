import numpy as np
import pandas as pd


def compute(d):
    """Idiosyncratic volume-shock reversal (H1).

    shock = log(amount_t) - mean(log(amount), 60d)   [trailing, causal]
    factor = -cross_sectional_zscore(shock)  within active CSI500 universe.
    """
    amount = d["amount"].astype("float64")
    in_u = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    la = np.log(amount.where(amount > 0))
    base = la.rolling(60, min_periods=40).mean()
    shock = la - base

    # cross-sectional z-score per date, only over active universe
    s = shock.where(in_u)
    mu = s.mean(axis=1)
    sd = s.std(axis=1, ddof=0)
    z = s.sub(mu, axis=0).div(sd.replace(0, np.nan), axis=0)

    f = -z
    f = f.where(in_u)
    return f.astype("float64")

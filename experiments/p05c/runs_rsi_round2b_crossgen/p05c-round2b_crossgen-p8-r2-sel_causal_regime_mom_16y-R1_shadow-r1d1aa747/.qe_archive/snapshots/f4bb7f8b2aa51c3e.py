"""V1: Hard causal volatility-regime gate on medium-term skip momentum.

Regime (strictly causal, trailing-only):
  r_m(t)  = cross-sectional mean of daily stock returns (equal-weight market proxy)
  vol(t)  = std of r_m over trailing 252 days (ends at t)
  med(t)  = trailing 252-day median of vol over the PAST (vol up to t-1)
Gate: keep mom where vol(t) < med(t) (low-vol regime), else NaN (no signal).
"""
import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    c = d["hfq_close"]
    mom = c.shift(20) / c.shift(120) - 1
    ret = c / c.shift(1) - 1
    r_m = ret.mean(axis=1)
    vol = r_m.rolling(252, min_periods=60).std()
    med = vol.shift(1).rolling(252, min_periods=60).median()
    low_vol = ((vol < med) & vol.notna() & med.notna()).reindex(mom.index).fillna(False)
    low_df = pd.DataFrame(np.broadcast_to(low_vol.to_numpy()[:, None], mom.shape),
                          index=mom.index, columns=mom.columns)
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return mom.where(mask & low_df)

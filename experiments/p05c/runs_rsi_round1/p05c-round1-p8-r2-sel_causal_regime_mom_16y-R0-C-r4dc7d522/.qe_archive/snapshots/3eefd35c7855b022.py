"""V3: Strictly causal volatility-regime BLENDED skip-momentum (direction +1).

mom_100_20 z-scored cross-sectionally (causally, per-date), then weighted by a soft
regime weight: w=1.0 in low 252d-market-vol regimes, w=0.25 in high-vol regimes.
Regime: vol252 of EW market return vs expanding median of vol252 up to t-1. No future data.
"""
import numpy as np
import pandas as pd


def _causal_regime(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    ret = close / close.shift(1) - 1.0
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    mkt = ret.where(active).mean(axis=1)
    vol252 = mkt.rolling(252, min_periods=60).std()
    thr = vol252.shift(1).expanding(min_periods=60).median()
    high_vol = (vol252 > thr) & thr.notna()
    return high_vol


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    mom = close.shift(20) / close.shift(120) - 1.0
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    mom = mom.where(active)
    # per-date cross-sectional z (rank-free, causal within date t only)
    mu = mom.mean(axis=1)
    sd = mom.std(axis=1)
    z = mom.sub(mu, axis=0).div(sd.replace(0.0, np.nan), axis=0)
    high_vol = _causal_regime(d)
    w = pd.DataFrame(1.0, index=z.index, columns=z.columns)
    w = w.mask(high_vol, 0.25)
    return (z * w).where(active)

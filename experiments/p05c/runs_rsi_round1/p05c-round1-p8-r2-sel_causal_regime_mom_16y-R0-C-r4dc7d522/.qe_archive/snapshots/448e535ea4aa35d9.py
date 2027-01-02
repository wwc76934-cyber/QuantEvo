"""V2: Strictly causal volatility-regime GATED skip-momentum (direction +1).

mom_100_20 = close.shift(20)/close.shift(120) - 1, kept only in causally-identified
LOW 252d-market-vol regimes; set to 0.0 in high-vol regimes (hard gate).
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
    high_vol = _causal_regime(d)
    gated = mom.where(~high_vol, 0.0)  # keep mom in low-vol, 0 in high-vol
    return gated.where(active)

import numpy as np
import pandas as pd


def _universe_mask(d: dict) -> pd.DataFrame:
    return (d["in_csi500"] == 1) & (d["tradable"] == 1)


def compute(d: dict) -> pd.DataFrame:
    """
    H2: skip-momentum gated by STRICTLY CAUSAL 252d market-volatility regime.
    Regime: market ret = xsec mean daily ret of active universe; vol252 = rolling 252d std;
    threshold = expanding median of vol252 shifted 1 day (no full-sample stats, no lookahead).
    Factor = mom * 1{vol252 <= threshold}  (zero in high-vol regime).
    """
    close = d["hfq_close"]
    mask = _universe_mask(d)
    mom = close.shift(20) / close.shift(120) - 1.0
    ret1 = close / close.shift(1) - 1.0
    mret = ret1.where(mask).mean(axis=1)
    vol252 = mret.rolling(252, min_periods=126).std()
    thr = vol252.shift(1).expanding(min_periods=126).median()
    low_vol = (vol252 <= thr).astype(float)
    out = (mom.mul(low_vol, axis=0)).where(mask)
    return out.reindex_like(close)

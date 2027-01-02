import numpy as np
import pandas as pd


def compute(d):
    """Medium-term skip-momentum (close.shift(20)/close.shift(120)-1, dir=+1)
    blended with a STRICTLY CAUSAL 252-day market-volatility regime weight:
    full weight in LOW-vol regime, 0.3 in HIGH-vol regime.
    Regime: EW-universe daily return -> rolling 252d std shifted 1 day;
    threshold = expanding median of PAST vol only (no full-sample stats)."""
    close = d["hfq_close"]
    mom = close.shift(20) / close.shift(120) - 1.0
    act = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    ret1 = close / close.shift(1) - 1.0
    mkt = ret1.where(act).mean(axis=1)
    vol = mkt.rolling(252, min_periods=120).std().shift(1)
    exp_med = vol.shift(1).expanding(min_periods=60).median()
    low_reg = (vol < exp_med) | (exp_med.isna() & vol.notna())
    w = np.where(low_reg.values[:, None], 1.0, 0.3)
    w = pd.DataFrame(np.broadcast_to(w, mom.shape), index=mom.index, columns=mom.columns)
    mom = mom * w
    return mom.where(act)

"""H1 composite: VALUE + CASH YIELD + ILLIQUIDITY(60d), equal-weight rank mean.

Low-turnover 3-component composite for CSI500 enhancement, direction +1.
Each component is a per-date cross-sectional percentile rank (causal, no future
shifts, no full-sample normalization). Composite = NaN-aware mean requiring at
least 1 valid component (2009-2013 fundamentals are NaN -> composite there is
the illiquidity component only; disclosed in report). Masked to the active
universe (in_csi500 == 1 & tradable == 1).
"""
import numpy as np
import pandas as pd


def _mask(d):
    m = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return m.astype(float).replace(0, np.nan)


def comp_value(d):
    pe = d["pe_ttm"].where(d["pe_ttm"] > 0)
    pb = d["pb_mrq"].where(d["pb_mrq"] > 0)
    ep_r = (1.0 / pe).rank(axis=1, pct=True)
    bp_r = (1.0 / pb).rank(axis=1, pct=True)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mean = np.nanmean(np.stack([ep_r.values, bp_r.values], axis=0), axis=0)
    return pd.DataFrame(mean, index=ep_r.index, columns=ep_r.columns)


def comp_cash(d):
    close = d["hfq_close"].replace(0, np.nan)
    return (d["cfo_per_share"] / close).rank(axis=1, pct=True)


def comp_illiq(d):
    close = d["hfq_close"]
    ret1 = close / close.shift(1) - 1.0
    amihud = d["amount"] / ret1.abs().replace(0, np.nan)
    illiq = amihud.rolling(60, min_periods=40).mean()
    return (-illiq).rank(axis=1, pct=True)


def compute(d):
    parts = [comp_value(d), comp_cash(d), comp_illiq(d)]
    arr = np.stack([p.values for p in parts], axis=0)
    import warnings
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        mean = np.nanmean(arr, axis=0)
    sig = pd.DataFrame(mean, index=parts[0].index, columns=parts[0].columns)
    return sig * _mask(d)

import numpy as np
import pandas as pd


def _rank(df):
    return df.rank(axis=1, pct=True)


def compute(d):
    close = d["hfq_close"].astype("float64")
    amount = d["amount"].astype("float64")
    in500 = d["in_csi500"].astype("float64")
    trad = d["tradable"].astype("float64")

    mask = (in500 == 1.0) & (trad == 1.0)

    # 20-day price trend, causal
    trend = close / close.shift(20) - 1.0

    # activity expansion: 5-day mean amount vs prior 20-day mean amount
    short_amt = amount.rolling(5, min_periods=5).mean()
    long_amt = amount.shift(5).rolling(20, min_periods=20).mean()
    act = short_amt / long_amt

    # cross-sectional percentile ranks (0..1), ties average
    trend_r = _rank(trend)
    act_r = _rank(act)

    f = trend_r * act_r

    # common mask: require all inputs present
    valid = mask & trend.notna() & act.notna() & np.isfinite(f)
    f = f.where(valid)

    return f.astype("float64")

import numpy as np
import pandas as pd


def compute(d):
    """Challenge: same trend leg, activity leg is the LEVEL (not expansion).

    C_i,t = trend_rank_i,t * level_rank_i,t
    level_i,t = mean(amount_i,t-24..t-5)  (prior 20-day average amount).

    IMPORTANT: the availability mask is IDENTICAL to main's valid set
    (mask & trend.notna() & act_expansion.notna()), so the challenge is
    evaluated on exactly the same dates and securities as main.
    """
    close = d["hfq_close"].astype("float64")
    amount = d["amount"].astype("float64")
    in500 = d["in_csi500"].astype("float64")
    trad = d["tradable"].astype("float64")

    mask = (in500 == 1.0) & (trad == 1.0)

    # 20-day price trend (same as main)
    trend = close / close.shift(20) - 1.0

    # main's activity expansion, used ONLY to reproduce main's valid mask
    short_amt = amount.rolling(5, min_periods=5).mean()
    long_amt = amount.shift(5).rolling(20, min_periods=20).mean()
    act = short_amt / long_amt

    # challenge activity LEVEL: prior 20-day average amount
    level = long_amt

    # cross-sectional percentile ranks
    trend_r = trend.rank(axis=1, pct=True)
    level_r = level.rank(axis=1, pct=True)

    f = trend_r * level_r

    # identical availability mask to main
    valid = mask & trend.notna() & act.notna() & np.isfinite(f)
    f = f.where(valid)

    return f.astype("float64")

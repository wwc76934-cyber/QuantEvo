import numpy as np
import pandas as pd


def compute(d):
    """Challenge: same trend leg, activity leg is the LEVEL (not expansion).

    C_i,t = trend_rank_i,t * level_rank_i,t
    level_i,t = mean(amount_i,t-24..t-5)  (prior 20-day average amount).
    Same dates, same mask, same target as main. Fresh implementation.
    """
    close = d["hfq_close"].astype("float64")
    amount = d["amount"].astype("float64")
    in500 = d["in_csi500"].astype("float64")
    trad = d["tradable"].astype("float64")

    mask = (in500 == 1.0) & (trad == 1.0)

    # 20-day price trend
    trend = close / close.shift(20) - 1.0

    # activity LEVEL: prior 20-day average amount, computed via cumsum
    amt = amount.where(mask)
    cs = amt.cumsum()
    n = amt.notna().cumsum()
    # window [t-24, t-5] inclusive -> shift(5) then rolling(20)
    win_sum = cs.shift(5) - cs.shift(25)
    win_cnt = n.shift(5) - n.shift(25)
    level = win_sum / win_cnt.where(win_cnt >= 20)

    # cross-sectional percentile ranks
    trend_r = trend.where(mask).rank(axis=1, pct=True)
    level_r = level.where(mask).rank(axis=1, pct=True)

    f = trend_r * level_r

    valid = mask & trend.notna() & level.notna() & np.isfinite(f)
    f = f.where(valid)

    return f.astype("float64")

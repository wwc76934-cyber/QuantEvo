import numpy as np
import pandas as pd


def _xrank(df):
    """Cross-sectional percentile rank per date -> [0,1]."""
    return df.rank(axis=1, pct=True)


def _ret(close, n):
    return close / close.shift(n) - 1.0


def compute(data):
    """Factor under test, direction +1 (higher predicts higher 5d fwd returns).

    Current hypothesis: H3 liquidity-adjusted momentum.
    Classic 12-1 momentum (230d return skipping most recent 20d), then
    down-weighted by recent turnover: quiet winners score higher than
    crowded, heavily-traded ones. f = rank(mom) * (1.5 - rank(avg turn 60d)).
    Signal smoothed 20d for low turnover; strictly causal (t and earlier only).
    """
    close = data["hfq_close"]
    turn = data["turn"]

    mom = _ret(close, 230) - _ret(close, 20)
    trank = _xrank(turn.rolling(60, min_periods=40).mean())
    f = _xrank(mom) * (1.5 - trank)

    # low-turnover discipline: 20d smooth of the cross-sectional signal
    f = f.rolling(20, min_periods=20).mean()
    # mask to CSI500 membership
    mask = data["in_csi500"] > 0
    f = f.where(mask)
    return f

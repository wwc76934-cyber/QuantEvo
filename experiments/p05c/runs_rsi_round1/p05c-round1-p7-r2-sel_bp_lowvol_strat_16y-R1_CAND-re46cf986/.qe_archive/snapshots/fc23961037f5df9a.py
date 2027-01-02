import numpy as np
import pandas as pd


def _universe_mask(d):
    """Active CSI500 members that are tradable on date t."""
    return (d["in_csi500"] == 1) & (d["tradable"] == 1)


def _bp(d):
    """Book-to-price = 1/pb_mrq. Rank-robust to near-zero PB outliers."""
    pb = d["pb_mrq"]
    return 1.0 / pb.where(pb > 0)


def _vol60(d):
    """60-day realized volatility of daily returns (past window only, causal)."""
    ret = d["hfq_close"].pct_change(fill_method=None)
    return ret.rolling(60, min_periods=40).std()


def _xrank(df):
    """Cross-sectional percentile rank per date among valid (non-NaN) cells."""
    return df.rank(axis=1, pct=True)


def compute(d):
    """Composite Value + Low-Vol factor: 0.5*rank(BP) + 0.5*rank(-vol60).

    Direction +1: cheap (high BP) and calm (low vol60) score high.
    Strictly causal: uses only data up to and including date t.
    """
    mask = _universe_mask(d)
    bp = _bp(d).where(mask)
    vol = _vol60(d).where(mask)

    score = 0.5 * _xrank(bp) + 0.5 * _xrank(-vol)
    return score.where(mask)

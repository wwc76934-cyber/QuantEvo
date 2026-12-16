import numpy as np
import pandas as pd

def compute(d):
    """Final composite (direction +1): equal-weight cross-sectional ranks of
    A) earnings yield EP = 1/pe_ttm (positive PE only)  -- slow value signal
    B) turnover-adjusted momentum: rank(mom120) - rank(avg turn 60d) -- low-turnover momentum
    Strictly causal (rolling/shift only), masked to in_csi500==1 & tradable==1."""
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # Component A: earnings yield
    pe = d["pe_ttm"].where(mask)
    ep = (1.0 / pe.where(pe > 0)).rank(axis=1, pct=True)

    # Component B: turnover-adjusted momentum
    close = d["hfq_close"].where(mask)
    mom120 = close / close.shift(120) - 1.0
    turn60 = d["turn"].where(mask).rolling(60, min_periods=40).mean()
    tam = (mom120.rank(axis=1, pct=True) - turn60.rank(axis=1, pct=True)).rank(axis=1, pct=True)

    composite = (ep.fillna(0.5) + tam.fillna(0.5)) / 2.0
    return composite.where(mask)

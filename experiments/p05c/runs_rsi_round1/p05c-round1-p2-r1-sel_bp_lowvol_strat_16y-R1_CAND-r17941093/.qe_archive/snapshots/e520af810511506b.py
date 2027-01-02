"""
Factor: Book-to-Price + 60-day Low Realized Volatility composite (direction +1)
Task: sel_bp_lowvol_strat_16y (Tier 4)

Variants (selected via env FACTOR_VARIANT):
  - "value":     rank of bp = 1/pb_mrq                (H1 standalone leg)
  - "lowvol":    rank of -vol60                       (H2 standalone leg)
  - "composite": 0.5*rank(bp) + 0.5*rank(-vol60)      (H3 head-to-head composite)

Causality guarantees:
  * vol60 uses only returns up to and including date t (rolling window of past data).
  * Cross-sectional ranks are computed per-date (no full-sample normalization).
  * No shift(-k), no lookahead; inactive cells (not in CSI500 or not tradable) are NaN.
"""
import os
import numpy as np
import pandas as pd

VARIANT = os.environ.get("FACTOR_VARIANT", "composite")


def _xrank(df: pd.DataFrame) -> pd.DataFrame:
    """Per-date cross-sectional percentile rank in [0,1]; NaN preserved."""
    return df.rank(axis=1, pct=True)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    pb = d["pb_mrq"]
    close = d["hfq_close"]
    in_uni = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # --- Value leg: Book-to-Price = 1 / pb_mrq (PIT daily book-to-market proxy)
    # Negative/zero book equity (pb <= 0) yields bp <= 0; rank handles ordering.
    bp = 1.0 / pb.replace([np.inf, -np.inf], np.nan)

    # --- Low-vol leg: 60-day realized volatility of daily log returns (past only)
    logret = np.log(close / close.shift(1))  # return over [t-1, t], known at t
    vol60 = logret.rolling(window=60, min_periods=40).std()

    value_score = _xrank(bp)
    lowvol_score = _xrank(-vol60)

    if VARIANT == "value":
        score = value_score
    elif VARIANT == "lowvol":
        score = lowvol_score
    else:  # composite: equal-weight rank average
        score = 0.5 * value_score + 0.5 * lowvol_score

    return score.where(in_uni)

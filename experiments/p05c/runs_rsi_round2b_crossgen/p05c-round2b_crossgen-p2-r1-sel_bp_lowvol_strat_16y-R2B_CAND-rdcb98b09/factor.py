"""Tier-4 factor: Book-to-Price (1/pb_mrq) + 60-day low realized volatility composite.

Strictly causal:
- vol60 uses only past daily returns (rolling 60d, min_periods=45).
- Cross-sectional percentile ranks are computed per date (no cross-date lookahead).
- No shift(-k), no full-sample normalization, no future information.
- Output masked to the active universe (in_csi500 == 1 & tradable == 1); NaN elsewhere.

FACTOR_VARIANT environment variable selects which arm `compute` returns
('bp' | 'lowvol60' | 'composite'); default is the composite. This switch exists
only for head-to-head receipt comparison during research.
"""

import os

import numpy as np
import pandas as pd

_VARIANT = os.environ.get("FACTOR_VARIANT", "composite")


def _xs_rank(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional percentile rank per date (rows=dates, cols=stocks)."""
    return df.rank(axis=1, pct=True)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    pb = d["pb_mrq"]
    in_u = d["in_csi500"]
    trad = d["tradable"]

    mask = (in_u == 1) & (trad == 1)
    mask = mask.fillna(False)

    # ---- Leg A: book-to-price = 1 / pb_mrq (cheapness), NaN for non-positive pb
    pb_pos = pb.where(pb > 0)
    bp = 1.0 / pb_pos

    # ---- Leg B: 60-day realized volatility of daily returns (past-only)
    ret1 = close.pct_change(fill_method=None)
    vol60 = ret1.rolling(60, min_periods=45).std()

    # ---- Cross-sectional ranks in [0, 1], per date
    r_bp = _xs_rank(bp)            # high = cheap  -> direction +1
    r_lowvol = -_xs_rank(vol60)    # low vol -> high score -> direction +1
    r_lowvol = _xs_rank(r_lowvol)  # re-map to [0,1] percentile scale

    variant = _VARIANT
    if variant == "bp":
        score = r_bp
    elif variant == "lowvol60":
        score = r_lowvol
    else:
        score = 0.5 * r_bp + 0.5 * r_lowvol

    score = score.where(mask)
    return score

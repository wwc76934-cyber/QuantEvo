# Tier 4 final factor: Downside realized volatility (below-zero semivariance), 60d window,
# EMA-smoothed (span 20) for low-turnover implementation.
# Direction +1: lower downside semivol -> higher 5d forward return.
#
# Evidence base (archived receipts):
#   exp-005 (unsmoothed 60d): IC=0.0278, NW t=4.10, p=4e-5; resid(size,ind,beta) t=7.61;
#   implied biweekly turnover 6.15 (vs 8.18 @40d, 13.14 @20d).
#   Smoothing is applied to further cut turnover (H3) — ewm is recursive/causal (past-only).
import numpy as np
import pandas as pd

WINDOW = 60
EMA_SPAN = 20


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    # strictly backward daily returns: r_t = close_t / close_{t-1} - 1
    ret = close.pct_change(fill_method=None)
    neg_ret = ret.clip(upper=0.0)  # downside moves only
    dvol = np.sqrt((neg_ret**2).rolling(WINDOW, min_periods=int(WINDOW * 0.8)).mean())
    factor = -dvol
    # causal exponential smoothing (recursive, uses only current+past values)
    factor = factor.ewm(span=EMA_SPAN, min_periods=EMA_SPAN // 2).mean()
    return factor.where(mask)

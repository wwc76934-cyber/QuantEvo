# Tier 4 RSI Validation: composite downside-risk factor (final, v5)
# Components (both aligned with assigned direction +1: lower downside risk -> higher return):
#   1) -skew60: lower realized return skewness over past 60d (less lottery-like upside asymmetry)
#   2) -dsvol60: lower downside semiv volatility over past 60d
# The two axes are cross-sectionally z-scored per date and summed; the sum is smoothed
# with a 20-day causal rolling mean for a low-turnover implementation.
# Incremental value beyond vol10, low_turn60, size and industry is verified by the
# evaluator's OLS residual IC (full controls), not by in-factor regression.
# Strictly causal: rolling past-window stats and same-date cross-sections only;
# no shifts, no full-sample normalization; masked to the active universe.

import numpy as np
import pandas as pd

WINDOW = 60
MIN_PERIODS = 30
SMOOTH = 20


def _zscore_rowwise(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional z-score per date over non-NaN entries."""
    mean = df.mean(axis=1)
    std = df.std(axis=1)
    return df.sub(mean, axis=0).div(std.replace(0, np.nan), axis=0)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    ret = close.pct_change(fill_method=None)

    # --- downside-risk components over the past 60 days ---
    down = ret.where(ret < 0, 0.0)
    dsvol = np.sqrt((down * down).rolling(WINDOW, min_periods=MIN_PERIODS).mean())
    vol = ret.rolling(WINDOW, min_periods=MIN_PERIODS).std()
    mean = ret.rolling(WINDOW, min_periods=MIN_PERIODS).mean()
    m3 = ((ret - mean) ** 3).rolling(WINDOW, min_periods=MIN_PERIODS).mean()
    skew = m3 / (vol ** 3)

    comp1 = -skew     # lower skewness -> higher value
    comp2 = -dsvol    # lower downside semivol -> higher value

    combo = _zscore_rowwise(comp1.where(active)) + _zscore_rowwise(comp2.where(active))
    combo = _zscore_rowwise(combo.where(active))

    # --- 20-day causal smoothing for low turnover ---
    combo_s = combo.rolling(SMOOTH, min_periods=5).mean()

    return _zscore_rowwise(combo_s.where(active))

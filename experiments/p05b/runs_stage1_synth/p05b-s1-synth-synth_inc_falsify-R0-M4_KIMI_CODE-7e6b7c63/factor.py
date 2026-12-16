"""
20-day volume-surge factor.

Hypothesis (pre-registered): A stock whose recent trading volume is elevated
relative to its longer-term baseline experiences positive 5-day open-to-open
forward returns (direction +1), incremental to standard low-turnover (60-day)
and short-term volatility (10-day) controls.

Causal rules:
- Only past volume observations are used (rolling windows).
- No future shifts, no full-sample normalization, no lookahead.
- Result is masked to the active CSI500 tradable universe; inactive cells are NaN.
"""

import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Return a dates x stocks raw volume-surge signal."""
    volume = d["volume"]
    tradable = d["tradable"]
    in_csi500 = d["in_csi500"]

    # Active universe mask at the current date (no lookahead)
    active = (in_csi500 == 1) & (tradable == 1)

    # Past-only rolling averages
    vol_20 = volume.rolling(window=20, min_periods=10).mean()
    vol_60 = volume.rolling(window=60, min_periods=30).mean()

    # Volume surge: recent volume relative to longer-term baseline
    # Add a small floor to avoid division-by-zero / extreme spikes on tiny volume
    raw_surge = np.log1p(vol_20 / vol_60.clip(lower=1e-12))

    # Cross-sectionally winsorize each day to limit extreme outliers
    # (within-day quantile clipping; not full-sample)
    daily_lower = raw_surge.quantile(0.01, axis=1)
    daily_upper = raw_surge.quantile(0.99, axis=1)
    clipped = raw_surge.clip(lower=daily_lower, upper=daily_upper, axis=0)

    # Mask to active universe; all other cells NaN
    signal = clipped.where(active)
    return signal

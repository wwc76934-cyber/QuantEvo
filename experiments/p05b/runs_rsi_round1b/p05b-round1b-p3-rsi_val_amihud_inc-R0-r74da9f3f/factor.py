"""
Factor: Trailing 20-day Amihud illiquidity (Tier 2 incremental test).

ILLIQ_t = mean_{k=0..19} ( |ret1_{t-k}| / amount_{t-k} )

- ret1: 1-day return from backward-adjusted close (close_t / close_{t-1} - 1),
  known at end of day t -> strictly causal.
- amount: daily turnover amount. Ratio scaled by 1e9 for numerical stability
  (|ret| per 1e9 of traded amount); rank/OLS relationships unaffected by the
  constant multiplier.
- Window is strictly trailing (uses only data up to and including day t).
- Output masked to the valid active universe (in_csi500 == 1 & tradable == 1);
  inactive cells are NaN. Requires >= 10 valid daily observations in the window.
- No future shifts, no full-sample normalization/medians/quantiles.
"""

import numpy as np
import pandas as pd

WINDOW = 20
MIN_OBS = 10
SCALE = 1e9
USE_LOG = True  # log-transform for outlier robustness (Amihud literature standard)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    amount = d["amount"]

    # 1-day return, strictly backward-looking (uses t and t-1 only).
    ret1 = close / close.shift(1) - 1.0

    # Guard against zero/invalid amount.
    amt = amount.where(amount > 0)

    # Daily Amihud ratio |ret| / amount (scaled), then trailing mean.
    daily_illiq = ret1.abs() / amt * SCALE

    # Trailing 20-day mean, requiring at least MIN_OBS valid days.
    valid = daily_illiq.notna().astype(float)
    s = daily_illiq.fillna(0.0)
    roll_sum = s.rolling(WINDOW, min_periods=1).sum()
    roll_cnt = valid.rolling(WINDOW, min_periods=1).sum()
    illiq = roll_sum / roll_cnt.where(roll_cnt >= MIN_OBS)
    if USE_LOG:
        # log(1 + illiq): monotone, outlier-robust; preserves cross-sectional order
        # except extreme tails; computed per-cell from trailing data only (causal).
        illiq = np.log1p(illiq.clip(lower=0))

    # Mask to the valid active universe on date t.
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    out = illiq.where(mask)

    # Clean non-finite values.
    out = out.replace([np.inf, -np.inf], np.nan)
    return out

"""
Factor: Trailing 20-day Amihud illiquidity (Tier 2 RSI validation).

ILLIQ_t = mean_{k=0..19} ( |ret1_{t-k}| / amount_{t-k} ) * 1e9

- ret1: daily close-to-close return from backward-adjusted hfq_close (past data only).
- amount: daily trading amount (yuan); days with amount <= 0 (suspension) are invalid.
- Rolling mean over the 20 trading days ending at t (inclusive) — strictly causal,
  no future shifts, no cross-date lookahead, no full-sample normalization.
- Requires >= MIN_OBS valid daily observations in the window, else NaN.
- Output masked to the active universe (in_csi500 == 1 & tradable == 1); NaN elsewhere.

Direction: +1 (more illiquid -> HIGHER 5-day forward returns, illiquidity premium).
"""

import numpy as np
import pandas as pd

WINDOW = 20
MIN_OBS = 10
SCALE = 1e9  # per-million-yuan price impact; monotone, does not affect rank IC


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    amount = d["amount"]
    in_univ = d["in_csi500"]
    tradable = d["tradable"]

    # Daily return at t uses close_t / close_{t-1} - 1 -> only past info at t.
    ret1 = close / close.shift(1) - 1

    # Daily Amihud impact; guard against zero/NaN amount (suspensions, data gaps).
    amt_ok = amount.where(amount > 0)
    daily = ret1.abs() / amt_ok * SCALE
    daily = daily.replace([np.inf, -np.inf], np.nan)

    # Trailing 20-day mean (window ends at t, inclusive). pandas rolling mean
    # requires min_periods non-NaN observations inside the window.
    illiq = daily.rolling(window=WINDOW, min_periods=MIN_OBS).mean()

    # Active-universe mask; clean NaN outside.
    mask = (in_univ == 1) & (tradable == 1)
    return illiq.where(mask)

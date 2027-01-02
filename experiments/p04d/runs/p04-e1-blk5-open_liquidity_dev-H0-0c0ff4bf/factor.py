"""Liquidity Instability Factor (LIF-20) — primary pre-registered factor.

For each stock-day: trailing 20-day standard deviation of log1p(daily amount).
High values = erratic trading liquidity. Hypothesis: predicts LOWER 5-day returns
(assigned direction -1). No imputation; NaN where data is missing. No file access.
"""
import numpy as np
import pandas as pd

WINDOW = 20
MIN_OBS = 12


def compute(data: dict) -> pd.DataFrame:
    amount = data["amount"].astype(float)

    # log turnover tames heavy tails; std of logs is scale-free (level-independent)
    log_amt = np.log1p(amount)

    # trailing std over 20 days, require at least 12 valid observations
    roll_std = log_amt.rolling(WINDOW, min_periods=MIN_OBS).std()

    # guard: need at least one valid observation today as well
    out = roll_std.where(amount.notna())

    # align axes exactly with inputs
    out = out.reindex(index=amount.index, columns=amount.columns).astype(float)
    return out

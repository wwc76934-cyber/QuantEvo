"""Liquidity Instability (LI): volatility of daily log-changes in traded value.

Hypothesis (pre-registered in notes.md): higher liquidity instability predicts
LOWER 5-day returns (direction -1). No imputation; NaN where inputs are missing.

Trial log:
- exp-001-94b34de8 (primary, this file): mean RankIC -0.02144, NW t -2.99,
  p 0.0028, days 468 -> supports direction -1.
- exp-002-9d4dbcba (trial 2, LI residualized on reversal+volatility): mean
  RankIC -0.00227, t -0.26, p 0.79 -> no incremental evidence beyond basics.
"""
import numpy as np
import pandas as pd


def compute(data):
    amount = data["amount"]

    # log traded value; NaN (not imputed) where amount missing or non-positive
    log_amt = np.log(amount.where(amount > 0))

    # daily liquidity churn: day-over-day log-change in traded value
    dlog = log_amt - log_amt.shift(1)

    # instability = rolling std of churn over the past 20 trading days
    li = dlog.rolling(window=20, min_periods=10).std()

    return li.astype(float)

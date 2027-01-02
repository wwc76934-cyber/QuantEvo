import numpy as np
import pandas as pd


def compute(data):
    """Liquidity instability: trailing 20d std of daily log changes in dollar volume.

    Higher values = more unstable trading liquidity. Hypothesis: predicts
    LOWER 5-day forward returns (assigned direction -1).
    Returns float DataFrame dates x instruments, NaN for gaps, no imputation.
    """
    amount = data["amount"]

    # Daily log change in dollar volume; zeros/missing stay NaN (no imputation)
    log_amt = np.log(amount.where(amount > 0))
    dlog = log_amt.diff()

    # Trailing 20-day instability of liquidity flow
    instab = dlog.rolling(20, min_periods=12).std()

    # Guard: ensure float output with identical axes
    return instab.astype(float)

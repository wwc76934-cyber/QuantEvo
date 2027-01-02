import numpy as np
import pandas as pd

WINDOW = 20   # trailing window for instability
MIN_OBS = 10  # require at least 10 valid liquidity observations


def compute(data):
    """Daily instability of trading liquidity (primary factor).

    liq_t = log(1 + amount_t).  Daily churn d_t = liq_t - liq_{t-1}.
    Factor = rolling std of d over the past WINDOW days (>= MIN_OBS valid).
    High value = erratic day-to-day liquidity (bursts/dry-ups). NaN preserved,
    no imputation. Pre-registered expected direction: -1 (higher instability
    -> lower 5-day forward returns). Incremental-test variant (residualized
    vs vol20/ret5/liq-level) was evaluated separately and was null; see
    report.md.
    """
    amount = data["amount"]
    liq = np.log1p(amount.astype(float))
    d = liq - liq.shift(1)

    # rolling std over trailing WINDOW days (including today), min_periods
    instab = d.rolling(WINDOW, min_periods=MIN_OBS).std()

    # guard: non-finite values -> NaN; constant liquidity (std 0) kept as is
    instab = instab.replace([np.inf, -np.inf], np.nan)
    return instab

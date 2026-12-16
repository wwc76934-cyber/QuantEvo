import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Trailing 20-day Amihud illiquidity: mean(|ret1| / amount) over past 20 days.

    Direction +1: more illiquid stocks predict HIGHER 5-day forward returns.
    Strictly causal: uses only data up to and including date t; no future shifts,
    no full-sample normalization. Output is NaN outside the active universe
    (in_csi500 == 1 and tradable == 1).
    """
    close = d["hfq_close"]
    amount = d["amount"]

    # Daily return from past data only (t vs t-1).
    ret1 = close / close.shift(1) - 1.0

    # Daily Amihud measure; guard against zero/missing amount.
    illiq_daily = ret1.abs() / amount.where(amount > 0)

    # Trailing 20-day mean, window ends at t (inclusive) -> causal.
    amihud20 = illiq_daily.rolling(20, min_periods=10).mean()

    # Log transform (monotone; preserves ranks) to tame extreme right skew
    # for the OLS residual regression and numerical stability.
    factor = np.log(amihud20.where(amihud20 > 0))

    # Active universe mask.
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return factor.where(mask)

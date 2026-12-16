import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Trailing 20-day Amihud illiquidity: mean(|ret1| / amount).

    Final version (Trial 1 code, re-archived). A 60-day window refinement
    (Trial 2) produced weaker raw IC (0.0187 vs 0.0286) and significantly
    NEGATIVE full-control residual IC (-0.0121, t=-6.59), so the 20-day
    window is retained.

    Strictly causal: uses only information up to and including date t.
    - ret1  = hfq_close / hfq_close.shift(1) - 1  (past two closes only)
    - illiq = |ret1| / amount, defined only on days where the stock is
      tradable, in the active universe, and amount > 0 (no division blowups).
    - factor = trailing 20-day mean of illiq (min_periods=10 valid days),
      final-masked to the active universe at date t; NaN elsewhere.
    """
    close = d["hfq_close"]
    amount = d["amount"]
    tradable = d["tradable"]
    in_univ = d["in_csi500"]

    ret1 = close / close.shift(1) - 1.0

    valid_day = (tradable == 1) & (in_univ == 1) & (amount > 0) & ret1.notna()
    illiq = ret1.abs() / amount.where(amount > 0)
    illiq = illiq.where(valid_day)

    factor = illiq.rolling(20, min_periods=10).mean()

    active_now = (tradable == 1) & (in_univ == 1)
    factor = factor.where(active_now)
    factor = factor.replace([np.inf, -np.inf], np.nan)
    return factor

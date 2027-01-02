import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """v1: Raw trailing 60-day downside semi-volatility, negated.

    dsemivol60 = std of negative daily returns over trailing 60 days
    (only r < 0 observations, min 10 negative days). Factor = -dsemivol60
    so that LOWER downside risk predicts HIGHER 5-day returns (direction +1).
    Strictly causal: rolling window uses only past data. Masked to the
    active universe (in_csi500 == 1 & tradable == 1).
    """
    close = d["hfq_close"]
    ret = close.pct_change(fill_method=None)

    # Negative returns only; NaN elsewhere
    neg = ret.where(ret < 0.0)

    # Trailing 60d std of negative returns (min 10 negative observations)
    dsemivol = neg.rolling(60, min_periods=10).std()

    factor = -dsemivol

    # Mask to valid active universe
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    factor = factor.where(mask)

    return factor

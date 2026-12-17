import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Final: Raw trailing 60-day downside semi-volatility, negated.

    dsemivol60 = std of negative daily returns over trailing 60 days
    (only r < 0 observations, min 10 negative days). Factor = -dsemivol60
    so that LOWER downside risk predicts HIGHER 5-day returns (direction +1).
    Strictly causal: rolling window uses only past data. Masked to the
    active universe (in_csi500 == 1 & tradable == 1).

    Receipt (exp-001-43f61fb5): RankIC 0.02568, NW t 4.3088, p 2e-05.
    Incremental caveat: full-control residual IC 0.00126 (t=0.465) — the
    signal carries no incremental value beyond vol10/low_turn60/size/industry.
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

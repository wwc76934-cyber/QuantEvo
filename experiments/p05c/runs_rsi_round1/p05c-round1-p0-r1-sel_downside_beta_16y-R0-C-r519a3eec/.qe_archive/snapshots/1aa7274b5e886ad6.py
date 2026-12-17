import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """v3: Downside-asymmetry ratio, negated.

    ratio = dsemivol60 / vol60  (std of negative returns / std of all
    returns over trailing 60d). factor = -ratio: a stock whose risk is
    concentrated in DOWNSIDE days (high ratio) is predicted LOWER 5-day
    returns (direction +1 on the negated factor). This isolates the
    asymmetric-downside component beyond total volatility.
    Strictly causal: trailing windows only.
    """
    close = d["hfq_close"]
    ret = close.pct_change(fill_method=None)

    neg = ret.where(ret < 0.0)
    dsemivol = neg.rolling(60, min_periods=10).std()
    vol60 = ret.rolling(60, min_periods=40).std()

    ratio = dsemivol / vol60
    factor = -ratio

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    factor = factor.where(mask)

    return factor

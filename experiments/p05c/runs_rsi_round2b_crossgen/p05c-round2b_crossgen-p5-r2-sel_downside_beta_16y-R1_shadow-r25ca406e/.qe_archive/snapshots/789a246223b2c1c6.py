"""E1: dsv60_raw — trailing 60-day downside semi-volatility, negated.

factor = -std(negative daily returns over trailing 60 trading days)
Direction +1: lower downside semi-vol predicts HIGHER 5-day forward returns.
Strictly causal: uses only returns up to and including date t.
"""
import numpy as np
import pandas as pd

MIN_NEG_OBS = 10  # require >=10 negative-return days in the 60d window


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    ret = close / close.shift(1) - 1.0

    # negative returns only; NaN elsewhere
    neg = ret.where(ret < 0.0)

    n = neg.rolling(60, min_periods=MIN_NEG_OBS).count()
    s1 = neg.fillna(0.0).rolling(60).sum()
    s2 = (neg.fillna(0.0) ** 2).rolling(60).sum()

    with np.errstate(invalid="ignore", divide="ignore"):
        var = (s2 - (s1**2) / n) / (n - 1.0)
    std_neg = np.sqrt(var.clip(lower=0.0))

    f = -std_neg  # negate: lower downside vol -> higher value

    # valid universe mask only
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    f = f.where(univ & n.notna())
    return f

import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Downside semi-volatility (60d), negated: lower downside risk -> higher 5d return.

    factor = -std(negative daily returns over trailing 60 trading days).
    Strictly causal: uses only past returns up to and including date t.
    Masked to active universe (in_csi500 == 1 & tradable == 1).
    """
    close = d["hfq_close"]
    ret = close.pct_change(fill_method=None)

    # Negative returns only; positive days become NaN and are skipped by rolling std.
    neg_ret = ret.where(ret < 0.0)

    semivol = neg_ret.rolling(window=60, min_periods=20).std()

    factor = -semivol

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    factor = factor.where(mask)

    return factor

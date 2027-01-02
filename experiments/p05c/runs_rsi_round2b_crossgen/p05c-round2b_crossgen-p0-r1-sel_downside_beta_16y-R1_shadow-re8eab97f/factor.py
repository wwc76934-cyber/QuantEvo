import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Downside semi-volatility factor (raw v1).

    DSV60 = std of negative daily returns over trailing 60 days.
    Factor = -DSV60 (lower downside risk -> higher value). Direction: +1.
    Causal: rolling window ends at t. Masked to active universe.
    """
    close = d["hfq_close"]
    ret = close / close.shift(1) - 1
    neg = ret.where(ret < 0)
    f = -neg.rolling(60, min_periods=15).std()
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return f.where(mask)

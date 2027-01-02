import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Standalone low-volatility leg: LV60 = -vol60 (direction +1).

    vol60 = std of daily close-to-close returns over the past 60 trading
    days (min_periods=45), strictly backward-looking. Higher score =
    lower realized volatility. Masked to the active CSI500 tradable universe.
    """
    close = d["hfq_close"]
    ret1 = close.pct_change(fill_method=None)
    vol60 = ret1.rolling(60, min_periods=45).std()
    lv60 = -vol60
    uni = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    lv60 = lv60.where(uni)
    lv60 = lv60.rank(axis=1)
    return lv60.where(uni)

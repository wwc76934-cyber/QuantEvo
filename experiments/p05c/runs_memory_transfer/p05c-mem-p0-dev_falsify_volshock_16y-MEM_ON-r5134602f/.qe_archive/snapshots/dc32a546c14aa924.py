import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Trial 1: raw assigned signal (direction +1).

    pv_mom2 = 2-day price momentum * volume ratio (volume / 20d mean volume).
    Strictly causal: shift(2) and rolling(20) only look backward.
    Masked to the valid active universe (in_csi500 == 1 & tradable == 1);
    inactive cells are NaN.
    """
    close = d["hfq_close"]
    vol = d["volume"]

    ret2 = close / close.shift(2) - 1.0
    vol_ma20 = vol.rolling(20, min_periods=20).mean()
    vol_ratio = vol / vol_ma20

    f = ret2 * vol_ratio

    # replace non-finite values (zero/negative volume, missing data)
    f = f.replace([np.inf, -np.inf], np.nan)

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    f = f.where(mask)

    return f

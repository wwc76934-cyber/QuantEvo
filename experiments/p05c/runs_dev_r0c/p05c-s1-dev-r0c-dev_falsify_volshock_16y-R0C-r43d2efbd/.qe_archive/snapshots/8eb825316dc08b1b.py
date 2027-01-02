import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Assigned signal (direction +1): 2-day price momentum amplified by
    volume ratio vs trailing 20-day mean volume.

        pvshock2 = (close_t / close_{t-2} - 1) * (volume_t / mean(volume_{t-19..t}))

    Strictly causal: only backward-looking shifts/rollings. Masked to the
    valid active universe (in_csi500 == 1 & tradable == 1); inactive or
    insufficient-history cells are NaN.
    """
    close = d["hfq_close"]
    volume = d["volume"]
    in_csi500 = d["in_csi500"]
    tradable = d["tradable"]

    # 2-day price momentum (t vs t-2), backward-looking.
    ret2 = close / close.shift(2) - 1.0

    # Volume ratio vs trailing 20-day mean (includes day t; no future data).
    vol_ma20 = volume.rolling(20, min_periods=20).mean()
    vol_ratio = volume / vol_ma20.replace(0.0, np.nan)

    factor = ret2 * vol_ratio

    # Replace non-finite values with NaN.
    factor = factor.replace([np.inf, -np.inf], np.nan)

    # Valid active universe mask.
    mask = (in_csi500 == 1) & (tradable == 1)
    factor = factor.where(mask & ret2.notna() & vol_ratio.notna())

    return factor

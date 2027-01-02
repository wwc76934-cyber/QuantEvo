import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    volume = d["volume"]
    in_csi500 = d["in_csi500"]
    tradable = d["tradable"]
    vol_ma20 = volume.rolling(20, min_periods=20).mean()
    vol_ratio = volume / vol_ma20.replace(0.0, np.nan)
    factor = vol_ratio.replace([np.inf, -np.inf], np.nan)
    mask = (in_csi500 == 1) & (tradable == 1)
    factor = factor.where(mask & vol_ratio.notna())
    return factor

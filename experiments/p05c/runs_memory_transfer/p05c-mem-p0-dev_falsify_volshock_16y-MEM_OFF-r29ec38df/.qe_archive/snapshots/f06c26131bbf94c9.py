import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """PVOL2: short-term 2-day price-volume momentum.

    f = (close/close.shift(2) - 1) * (volume / volume.rolling(20).mean())

    Strictly causal: shift(2) uses prices up to t-2; rolling(20) mean at t uses
    volume up to and including day t (known at t close; forward target starts
    at open t+1). Masked to the valid active CSI500 universe.
    """
    close = d["hfq_close"]
    vol = d["volume"]

    ret2 = close / close.shift(2) - 1.0
    vma20 = vol.rolling(20, min_periods=20).mean()
    rvol = vol / vma20

    f = ret2 * rvol

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    f = f.where(mask & ret2.notna() & rvol.notna())
    return f

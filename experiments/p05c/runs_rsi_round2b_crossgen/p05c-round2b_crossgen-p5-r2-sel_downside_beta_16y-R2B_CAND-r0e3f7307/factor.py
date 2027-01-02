import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    ret = close.pct_change(fill_method=None)
    dn = ret.where(ret < 0, 0.0)
    semi = np.sqrt(dn.rolling(60, min_periods=30).mean().clip(lower=0.0))
    return -semi

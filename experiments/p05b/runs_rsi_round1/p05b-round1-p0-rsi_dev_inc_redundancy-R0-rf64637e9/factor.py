"""V2: 10-day smoothed intraday range amplitude, negated. factor = -mean_10d((high-low)/close)."""
import numpy as np
import pandas as pd

UNIVERSE = lambda d: (d["in_csi500"] == 1) & (d["tradable"] == 1)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    high, low, close = d["hfq_high"], d["hfq_low"], d["hfq_close"]
    amp = (high - low) / close.replace(0, np.nan)
    f = -amp.rolling(10, min_periods=5).mean()
    return f.where(UNIVERSE(d))

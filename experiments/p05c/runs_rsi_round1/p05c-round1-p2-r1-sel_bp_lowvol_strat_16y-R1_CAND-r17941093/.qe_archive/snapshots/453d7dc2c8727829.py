"""Standalone low-vol leg: rank of -60d realized volatility of daily log returns (direction +1). Causal, masked to CSI500 active universe."""
import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    in_uni = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    logret = np.log(close / close.shift(1))
    vol60 = logret.rolling(window=60, min_periods=40).std()
    return (-vol60).rank(axis=1, pct=True).where(in_uni)

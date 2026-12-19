import numpy as np
import pandas as pd


def _cs_z(df: pd.DataFrame) -> pd.DataFrame:
    x = df.astype("float64")
    mu = x.mean(axis=1, skipna=True)
    sd = x.std(axis=1, skipna=True, ddof=0)
    sd = sd.replace(0.0, np.nan)
    return x.sub(mu, axis=0).div(sd, axis=0)


def compute(d: dict) -> pd.DataFrame:
    high = d["hfq_high"].astype("float64")
    low = d["hfq_low"].astype("float64")
    close = d["hfq_close"].astype("float64")

    span = (high - low).replace(0.0, np.nan)
    # Close location value in [-1, 1]: +1 = closed at high, -1 = closed at low.
    # Uses only high/low/close: no open, no overnight gap.
    clv = ((close - low) - (high - close)) / span
    clv = clv.clip(-1.0, 1.0)

    # Decisive one-sided close -> expect continuation; mid-range close -> ambiguity
    f = _cs_z(clv)

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return f.where(mask).astype("float64")

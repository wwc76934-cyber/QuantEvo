import numpy as np
import pandas as pd


def reference(d):
    required = ["hfq_open", "hfq_close", "hfq_high", "hfq_low", "tradable", "in_csi500"]
    if not all(k in d for k in required):
        return (pd.DataFrame(), pd.DataFrame())

    def as_float(df):
        return df.astype("float64")

    open_ = as_float(d["hfq_open"])
    close = as_float(d["hfq_close"])
    high = as_float(d["hfq_high"])
    low = as_float(d["hfq_low"])
    tradable = as_float(d["tradable"])
    in_csi500 = as_float(d["in_csi500"])

    idx = close.index
    cols = close.columns

    def align(df):
        return df.reindex(index=idx, columns=cols).astype("float64")

    open_ = align(open_)
    high = align(high)
    low = align(low)
    tradable = align(tradable)
    in_csi500 = align(in_csi500)

    denom = high - low
    numer = high - np.maximum(open_, close)
    us = np.where(denom == 0.0, 0.0, numer / denom)
    us = pd.DataFrame(us, index=idx, columns=cols).astype("float64")
    us = us.where(np.isfinite(open_) & np.isfinite(high) & np.isfinite(low) & np.isfinite(close))

    us_roll = us.rolling(window=5, min_periods=5).mean()
    primary = -us_roll

    ret5 = close / close.shift(5) - 1.0

    active = (in_csi500 == 1.0) & (tradable == 1.0)
    joint = active & np.isfinite(primary) & np.isfinite(ret5)

    min_names = 30
    counts = joint.sum(axis=1)
    date_ok = counts >= min_names
    joint = joint & date_ok.values[:, None]

    main = primary.where(joint)

    challenge = pd.DataFrame(np.nan, index=idx, columns=cols, dtype="float64")
    for dt in idx:
        mask = joint.loc[dt].values
        if not mask.any():
            continue
        y = primary.loc[dt].values[mask]
        x = ret5.loc[dt].values[mask]
        if len(y) < 2:
            continue
        X = np.column_stack([np.ones(len(x)), x])
        beta, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
        resid = y - X @ beta
        row = np.full(len(cols), np.nan, dtype="float64")
        row[mask] = resid
        challenge.loc[dt] = row

    return (main.astype("float64"), challenge.astype("float64"))

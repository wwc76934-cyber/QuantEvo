import numpy as np
import pandas as pd


def reference(d):
    def _df(name):
        x = d[name]
        if not isinstance(x, pd.DataFrame):
            x = pd.DataFrame(x)
        return x.astype("float64")

    hfq_open = _df("hfq_open")
    hfq_close = _df("hfq_close")
    hfq_high = _df("hfq_high")
    hfq_low = _df("hfq_low")
    tradable = _df("tradable")
    in_csi500 = _df("in_csi500")

    idx = hfq_close.index
    cols = hfq_close.columns

    def _align(x):
        return x.reindex(index=idx, columns=cols).astype("float64")

    hfq_open = _align(hfq_open)
    hfq_close = _align(hfq_close)
    hfq_high = _align(hfq_high)
    hfq_low = _align(hfq_low)
    tradable = _align(tradable)
    in_csi500 = _align(in_csi500)

    prev_close = hfq_close.shift(1)
    denom_ok = prev_close.notna() & (prev_close > 0)
    raw_range = (hfq_high - hfq_low) / prev_close.where(denom_ok)
    range_ = raw_range.clip(lower=0.0)
    range_ = range_.where(hfq_high.notna() & hfq_low.notna() & denom_ok)

    short_mean = range_.rolling(window=5, min_periods=5).mean()
    long_mean = range_.rolling(window=60, min_periods=40).mean()

    signal = short_mean / long_mean.where(long_mean > 0) - 1.0
    signal = signal.where(long_mean.notna() & (long_mean > 0))

    base_mask = (
        in_csi500.eq(1.0)
        & tradable.eq(1.0)
        & hfq_high.notna()
        & hfq_low.notna()
        & hfq_close.notna()
        & prev_close.notna()
        & (prev_close > 0)
    )

    main = signal.where(base_mask)

    challenge = pd.DataFrame(np.nan, index=idx, columns=cols, dtype="float64")

    for dt in idx:
        s = signal.loc[dt]
        m = base_mask.loc[dt]
        valid = m & s.notna()
        if not valid.any():
            continue
        y = s[valid].to_numpy(dtype="float64")
        x = np.ones((y.shape[0], 1), dtype="float64")
        coef, _, _, _ = np.linalg.lstsq(x, y, rcond=None)
        resid = y - x @ coef
        challenge.loc[dt, valid] = resid

    return main, challenge

import numpy as np
import pandas as pd


def reference(d):
    def _get(name):
        df = d[name]
        if not isinstance(df, pd.DataFrame):
            df = pd.DataFrame(df)
        return df.astype(np.float64)

    hfq_open = _get("hfq_open")
    hfq_close = _get("hfq_close")
    hfq_high = _get("hfq_high")
    hfq_low = _get("hfq_low")
    tradable = _get("tradable")
    in_csi500 = _get("in_csi500")

    idx = hfq_close.index
    cols = hfq_close.columns

    def _align(x):
        return x.reindex(index=idx, columns=cols).astype(np.float64)

    o = _align(hfq_open)
    c = _align(hfq_close)
    h = _align(hfq_high)
    l = _align(hfq_low)
    tr = _align(tradable)
    cs = _align(in_csi500)

    valid_bar = o.notna() & c.notna() & h.notna() & l.notna()

    rng = h - l
    upper = h - np.maximum(o, c)
    ratio = upper / rng.where(rng > 0)
    ratio = ratio.where(valid_bar & (rng > 0))
    ratio = ratio.clip(lower=0.0, upper=1.0)

    shadow5 = ratio.rolling(window=5, min_periods=5).mean()
    factor = -shadow5

    mask = (cs == 1.0) & (tr == 1.0)
    mask = mask & factor.notna()

    main = factor.where(mask)

    ret5 = c / c.shift(5) - 1.0
    ret5 = ret5.where(mask)

    challenge = pd.DataFrame(np.nan, index=idx, columns=cols, dtype=np.float64)

    for dt in idx:
        y = main.loc[dt].to_numpy(dtype=np.float64)
        x = ret5.loc[dt].to_numpy(dtype=np.float64)
        good = np.isfinite(y) & np.isfinite(x)
        if good.sum() < 2:
            continue
        yv = y[good]
        xv = x[good]
        A = np.column_stack([np.ones(xv.shape[0], dtype=np.float64), xv])
        coef, _, _, _ = np.linalg.lstsq(A, yv, rcond=None)
        resid = yv - A @ coef
        row = np.full(y.shape[0], np.nan, dtype=np.float64)
        row[good] = resid
        challenge.loc[dt] = row

    challenge = challenge.where(mask)

    return main, challenge

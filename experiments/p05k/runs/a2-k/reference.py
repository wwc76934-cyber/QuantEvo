import numpy as np
import pandas as pd


def reference(d):
    def _get(name):
        if name not in d:
            return None
        x = d[name]
        if not isinstance(x, pd.DataFrame):
            x = pd.DataFrame(x)
        return x.astype(np.float64)

    volume = _get("volume")
    hfq_close = _get("hfq_close")
    tradable = _get("tradable")
    in_csi500 = _get("in_csi500")

    if volume is None or hfq_close is None or tradable is None or in_csi500 is None:
        return (pd.DataFrame(dtype=np.float64), pd.DataFrame(dtype=np.float64))

    idx = volume.index
    cols = volume.columns

    def _align(df):
        if df is None:
            return None
        return df.reindex(index=idx, columns=cols).astype(np.float64)

    volume = _align(volume)
    hfq_close = _align(hfq_close)
    tradable = _align(tradable)
    in_csi500 = _align(in_csi500)

    with np.errstate(divide="ignore", invalid="ignore"):
        logv = np.where(volume > 0, np.log(volume), np.nan)
        logv = pd.DataFrame(logv, index=idx, columns=cols)
        dv = logv - logv.shift(1)

        mu = dv.rolling(window=20, min_periods=20).mean()
        sd = dv.rolling(window=20, min_periods=20).std(ddof=1)

        z = (dv - mu) / sd
        z = z.where(np.isfinite(z) & (sd != 0))

        ret5 = hfq_close / hfq_close.shift(5) - 1.0

    base_mask = (
        (in_csi500 == 1.0)
        & (tradable == 1.0)
        & z.notna()
        & np.isfinite(z)
    )

    main = pd.DataFrame(np.nan, index=idx, columns=cols, dtype=np.float64)

    for dt in idx:
        m = base_mask.loc[dt].to_numpy()
        if not m.any():
            continue
        vals = z.loc[dt].to_numpy(dtype=np.float64)
        valid = m & np.isfinite(vals)
        n = int(valid.sum())
        if n < 5:
            continue
        v = vals[valid]
        mean_cs = v.mean()
        std_cs = v.std(ddof=1)
        if not np.isfinite(std_cs) or std_cs == 0.0:
            continue
        out = np.full(vals.shape, np.nan, dtype=np.float64)
        out[valid] = (v - mean_cs) / std_cs
        main.loc[dt] = out

    challenge = pd.DataFrame(np.nan, index=idx, columns=cols, dtype=np.float64)

    for dt in idx:
        m = base_mask.loc[dt].to_numpy()
        fvals = main.loc[dt].to_numpy(dtype=np.float64)
        rvals = ret5.loc[dt].to_numpy(dtype=np.float64)
        valid = m & np.isfinite(fvals) & np.isfinite(rvals)
        n = int(valid.sum())
        if n < 5:
            continue
        y = fvals[valid]
        x = rvals[valid]
        X = np.column_stack([np.ones(n, dtype=np.float64), x])
        coef, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
        resid = y - X @ coef
        out = np.full(fvals.shape, np.nan, dtype=np.float64)
        out[valid] = resid
        challenge.loc[dt] = out

    return (main, challenge)

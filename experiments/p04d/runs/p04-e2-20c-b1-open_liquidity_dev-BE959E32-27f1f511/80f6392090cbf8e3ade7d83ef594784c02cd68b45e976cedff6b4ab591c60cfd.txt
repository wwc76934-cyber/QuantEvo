import numpy as np
import pandas as pd

WINDOW = 20


def _zs(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional z-score, NaN-aware, no imputation."""
    arr = df.to_numpy(dtype=float)
    with np.errstate(invalid="ignore"):
        mu = np.nanmean(arr, axis=1, keepdims=True)
        sd = np.nanstd(arr, axis=1, keepdims=True)
    sd = np.where((sd == 0) | ~np.isfinite(sd), np.nan, sd)
    out = (arr - mu) / sd
    return pd.DataFrame(out, index=df.index, columns=df.columns)


def compute(data: dict) -> pd.DataFrame:
    close = data["hfq_close"]
    amount = data["amount"]

    # daily returns (no imputation)
    ret = close / close.shift(1) - 1

    # --- liquidity instability: rolling std of log Amihud price impact ---
    amt = amount.to_numpy(dtype=float)
    amt = np.where(np.isfinite(amt) & (amt > 0), amt, np.nan)
    r = ret.to_numpy(dtype=float)
    amihud = np.abs(r) / amt
    with np.errstate(invalid="ignore"):
        log_am = pd.DataFrame(np.log(np.where(amihud > 0, amihud, np.nan)),
                              index=close.index, columns=close.columns)
    liq_instab = log_am.rolling(WINDOW, min_periods=10).std()

    # --- basic controls ---
    vol20 = ret.rolling(WINDOW, min_periods=10).std()          # volatility
    rev5 = -(close / close.shift(5) - 1)                           # reversal (past 5d)

    y = _zs(liq_instab)
    z_vol = _zs(vol20)
    z_rev = _zs(rev5)

    # --- per-day cross-sectional OLS residual of y on [1, z_vol, z_rev] ---
    yv = y.to_numpy(dtype=float)
    Av = np.stack([z_vol.to_numpy(dtype=float), z_rev.to_numpy(dtype=float)], axis=2)
    out = np.full(yv.shape, np.nan)
    n_rows, n_cols = yv.shape
    for i in range(n_rows):
        yi = yv[i]
        ok = np.isfinite(yi)
        Acols = []
        for k in range(Av.shape[2]):
            ak = Av[i, :, k]
            ok = ok & np.isfinite(ak)
            Acols.append(ak)
        idx = np.where(ok)[0]
        if idx.size < 50:
            continue
        ym = yi[idx]
        Xm = np.column_stack([np.ones(idx.size)] + [c[idx] for c in Acols])
        try:
            beta, *_ = np.linalg.lstsq(Xm, ym, rcond=None)
            out[i, idx] = ym - Xm @ beta
        except Exception:
            continue

    resid = pd.DataFrame(out, index=close.index, columns=close.columns)
    return _zs(resid)

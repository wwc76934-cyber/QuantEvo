import numpy as np
import pandas as pd

W = 20          # lookback window (days)
MIN_OBS = 12    # min valid observations in window


def _zscore(df):
    """Cross-sectional z-score per row (day), NaN-safe."""
    mu = df.mean(axis=1)
    sd = df.std(axis=1)
    return df.sub(mu, axis=0).div(sd.where(sd > 0), axis=0)


def compute(data):
    """Liquidity Churn Instability (LCI), orthogonalized to vol20 and rev5.

    Returns float DataFrame dates x instruments, NaN for gaps.
    """
    close = data["hfq_close"]
    amount = data["amount"]
    tradable = data["tradable"]

    # --- raw instability: RMS of daily changes in log dollar volume ---
    loga = np.log(amount.where(amount > 0))
    dlog = loga - loga.shift(1)
    ms = (dlog ** 2).rolling(W, min_periods=MIN_OBS).mean()
    lci = np.sqrt(ms)

    # --- basic controls ---
    ret1 = close.pct_change(fill_method=None)
    vol20 = ret1.rolling(W, min_periods=MIN_OBS).std()
    rev5 = close.pct_change(5, fill_method=None)

    # --- cross-sectional orthogonalization (OLS with intercept, per day) ---
    lz = _zscore(lci)
    vz = _zscore(vol20)
    rz = _zscore(rev5)

    out = pd.DataFrame(np.nan, index=close.index, columns=close.columns)
    X_all = pd.concat([vz, rz], axis=1)  # placeholder; build per-day below

    lci_v = lz.to_numpy()
    vol_v = vz.to_numpy()
    rev_v = rz.to_numpy()
    n, m = lci_v.shape
    for i in range(n):
        y = lci_v[i]
        ok = np.isfinite(y) & np.isfinite(vol_v[i]) & np.isfinite(rev_v[i])
        k = ok.sum()
        if k < 30:
            continue
        X = np.column_stack([np.ones(k), vol_v[i][ok], rev_v[i][ok]])
        beta, *_ = np.linalg.lstsq(X, y[ok], rcond=None)
        resid = y[ok] - X @ beta
        cols = np.where(ok)[0]
        out.iloc[i, cols] = resid

    # require the stock to be tradable today
    out = out.where(tradable == 1)
    return out

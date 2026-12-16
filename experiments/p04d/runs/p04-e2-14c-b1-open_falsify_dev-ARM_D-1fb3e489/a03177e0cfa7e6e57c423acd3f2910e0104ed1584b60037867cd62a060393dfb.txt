import numpy as np
import pandas as pd


def _xrank(df):
    """Cross-sectional percentile rank -> uniform [0,1], NaN preserved."""
    return df.rank(axis=1, pct=True)


def _xs_z(df):
    m = df.mean(axis=1)
    s = df.std(axis=1, ddof=1)
    z = df.sub(m, axis=0).div(s.where(s > 0), axis=0)
    return z.replace([np.inf, -np.inf], np.nan)


def _xs_resid(y, X):
    """Per-day OLS residual of y on columns of X (dict of frames), NaN-aware."""
    Y = np.asarray(y.values, dtype=float)
    cols = [np.asarray(X[k].values, dtype=float) for k in X]
    ok = np.isfinite(Y)
    for c in cols:
        ok &= np.isfinite(c)
    n_ctrl = len(cols)
    resid = np.full(Y.shape, np.nan)
    T, N = Y.shape
    for t in range(T):
        m = ok[t]
        if m.sum() < 30:
            continue
        Xt = np.column_stack([c[t][m] for c in cols] + [np.ones(int(m.sum()))])
        yt = Y[t][m]
        if not np.all(np.isfinite(Xt)):
            continue
        try:
            beta, *_ = np.linalg.lstsq(Xt, yt, rcond=None)
            pred = Xt @ beta
        except Exception:
            continue
        resid[t][m] = yt - pred
    return pd.DataFrame(resid, index=y.index, columns=y.columns)


def compute(data):
    close = data['hfq_close']
    amount = data['amount']

    # --- liquidity instability components (trailing windows only, leak-free) ---
    log_amt = np.log(amount.where(amount > 0))
    liq_vol10 = log_amt.rolling(10, min_periods=8).std(ddof=1)          # 10d log-amount volatility
    a_mean20 = amount.rolling(20, min_periods=15).mean()
    a_std20 = amount.rolling(20, min_periods=15).std(ddof=1)
    amt_cv20 = a_std20 / a_mean20.where(a_mean20 > 0)                    # 20d amount CV

    # composite instability: average of cross-sectionally ranked components
    inst = (0.5 * _xrank(liq_vol10) + 0.5 * _xrank(amt_cv20)).replace([np.inf, -np.inf], np.nan)

    # --- controls ---
    ret1 = close.pct_change(fill_method=None)
    vol10 = ret1.rolling(10, min_periods=8).std(ddof=1)                  # 10d return volatility
    ret5 = close.pct_change(5, fill_method=None)                          # 5d reversal control

    # --- residualize instability on vol10 + ret5 (cross-sectional, per day) ---
    resid = _xs_resid(inst, {'vol10': _xs_z(vol10), 'ret5': _xs_z(ret5)})

    # tradability mask: only where instrument is a member and has data
    mask = data['in_csi500'].astype(float)
    if 'tradable' in data:
        mask = mask * data['tradable'].astype(float)
    mask = mask.where(mask > 0)
    out = resid * mask

    # higher instability -> LOWER 5d forward returns (assigned direction -1):
    # return raw residual (expect negative RankIC vs forward returns)
    return out.replace([np.inf, -np.inf], np.nan)

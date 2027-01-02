import numpy as np
import pandas as pd


def _xs_z(df):
    """Cross-sectional z-score per row (date)."""
    m = df.mean(axis=1)
    s = df.std(axis=1)
    return df.sub(m, axis=0).div(s.replace(0.0, np.nan), axis=0)


def compute(data):
    """Liquidity-instability signal, residualized against vol10 and ret5.

    Higher value = more liquidity instability (relative to what return
    volatility and short-term reversal already explain) -> predicted LOWER
    5-day open-to-open returns (assigned direction -1).

    Leak-free: every input uses only information available at date t.
    """
    close = data['hfq_close']
    amount = data['amount']
    tradable = data['tradable']
    in_idx = data['in_csi500']

    # --- controls -----------------------------------------------------------
    ret1 = np.log(close).diff()                      # daily log return
    vol10 = ret1.rolling(10, min_periods=6).std()    # 10d return volatility
    ret5 = close.pct_change(5)                       # past 5d return (reversal control)

    # --- liquidity instability ---------------------------------------------
    log_amt = np.log(amount.where(amount > 0))
    lamt10 = log_amt.rolling(10, min_periods=6).std()          # 10d log-amount vol
    a_mean = amount.rolling(20, min_periods=12).mean()
    a_std = amount.rolling(20, min_periods=12).std()
    amtcv20 = a_std / a_mean.where(a_mean > 0)                 # 20d amount CV

    li_raw = 0.5 * (_xs_z(lamt10) + _xs_z(amtcv20))

    # --- cross-sectional residualization vs controls (per date) -------------
    Y = li_raw.values.astype(float)
    X1 = vol10.values.astype(float)
    X2 = ret5.values.astype(float)

    resid = np.full(Y.shape, np.nan)
    n_rows = Y.shape[0]
    for i in range(n_rows):
        y = Y[i]
        x1 = X1[i]
        x2 = X2[i]
        ok = np.isfinite(y) & np.isfinite(x1) & np.isfinite(x2)
        n = ok.sum()
        if n < 30:
            continue
        yv = y[ok]
        x1v = x1[ok]
        x2v = x2[ok]
        # standardize controls for numerical stability
        s1 = x1v.std()
        s2 = x2v.std()
        if not np.isfinite(s1) or s1 < 1e-12 or not np.isfinite(s2) or s2 < 1e-12:
            continue
        x1v = (x1v - x1v.mean()) / s1
        x2v = (x2v - x2v.mean()) / s2
        X = np.column_stack([np.ones(n), x1v, x2v])
        try:
            beta, *_ = np.linalg.lstsq(X, yv, rcond=None)
        except np.linalg.LinAlgError:
            continue
        r = yv - X @ beta
        # re-standardize residual cross-sectionally (scale only, keeps sign)
        rs = r.std()
        if not np.isfinite(rs) or rs < 1e-12:
            continue
        r = (r - r.mean()) / rs
        resid[i, ok] = r

    out = pd.DataFrame(resid, index=close.index, columns=close.columns)

    # --- mask: tradable & CSI500 member & core inputs present ---------------
    mask = (tradable.fillna(0) > 0) & (in_idx.fillna(0) > 0)
    mask &= lamt10.notna() & amtcv20.notna() & vol10.notna() & ret5.notna()
    out = out.where(mask)
    return out

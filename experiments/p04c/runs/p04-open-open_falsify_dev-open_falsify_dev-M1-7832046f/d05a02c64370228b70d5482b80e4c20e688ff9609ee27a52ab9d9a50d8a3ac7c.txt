import numpy as np
import pandas as pd


def _xs_z(df):
    """Cross-sectional z-score per date, NaN-safe."""
    m = df.mean(axis=1)
    s = df.std(axis=1, ddof=1)
    z = df.sub(m, axis=0).div(s.replace(0, np.nan), axis=0)
    return z.where(np.isfinite(z))


def _roll_std(x, w):
    return x.rolling(w, min_periods=w).std(ddof=1)


def _roll_mean(x, w):
    return x.rolling(w, min_periods=w).mean()


def compute(data):
    """
    Liquidity-instability signal, residualized against vol10 and ret5.

    Raw instability (higher = more unstable liquidity; assigned direction -1,
    i.e. higher signal should predict LOWER 5-day returns):
      A) 10d std of log(amount)
      B) 20d CV of amount (std/mean)
    Both components required (no imputation). Combined as mean of
    cross-sectional z-scores, then each day we take the cross-sectional
    residual from an OLS of instability on [1, vol10, ret5]. The signal
    therefore contains only instability information orthogonal to standard
    10d return volatility and 5d reversal.

    Leak-free: all inputs use data up to and including day t; the evaluation
    target is open(t+6)/open(t+1)-1.
    """
    close = data['hfq_close']
    amount = data['amount']

    ret1 = np.log(close / close.shift(1))

    # --- raw liquidity instability ---
    log_amt = np.log(amount.where(amount > 0))
    instab_a = _xs_z(_roll_std(log_amt, 10))         # 10d log-amount vol
    m20 = _roll_mean(amount, 20)
    s20 = _roll_std(amount, 20)
    instab_b = _xs_z(s20 / m20.where(m20 > 0))       # 20d amount CV

    # require BOTH components (no imputation of either)
    instab = ((instab_a + instab_b) / 2.0).where(instab_a.notna() & instab_b.notna())

    # --- conditioning variables (standard known predictors) ---
    vol10 = _xs_z(_roll_std(ret1, 10))               # 10d return volatility
    ret5 = _xs_z(close.pct_change(5))                # 5d reversal

    idx, cols = instab.index, instab.columns
    Y = instab.to_numpy(dtype=float)
    V = vol10.reindex(index=idx, columns=cols).to_numpy(dtype=float)
    R = ret5.reindex(index=idx, columns=cols).to_numpy(dtype=float)
    ones = np.ones_like(Y)
    mask = np.isfinite(Y) & np.isfinite(V) & np.isfinite(R)

    out = np.full(Y.shape, np.nan)
    for i in range(Y.shape[0]):
        m = mask[i]
        if m.sum() < 30:
            continue
        Xd = np.column_stack([ones[i, m], V[i, m], R[i, m]])
        yd = Y[i, m]
        try:
            beta, *_ = np.linalg.lstsq(Xd, yd, rcond=None)
        except np.linalg.LinAlgError:
            continue
        resid = yd - Xd @ beta
        sd = resid.std(ddof=1)
        if not np.isfinite(sd) or sd <= 0:
            continue
        out[i, m] = (resid - resid.mean()) / sd

    return pd.DataFrame(out, index=idx, columns=cols)

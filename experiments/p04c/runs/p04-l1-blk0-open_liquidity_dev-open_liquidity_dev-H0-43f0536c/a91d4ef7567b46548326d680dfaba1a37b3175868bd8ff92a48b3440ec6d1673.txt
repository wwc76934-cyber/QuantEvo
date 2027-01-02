"""Daily instability of trading liquidity, incremental to volatility and reversal.

LIQ_INSTAB_RAW(t,i) = std over trailing 5 days of diff(log(amount))  (>=4 valid)
Main signal = cross-sectional OLS residual of LIQ_INSTAB_RAW on:
  - reversal: hfq_close(t)/hfq_close(t-5) - 1
  - volatility: std of daily log returns over trailing 20 days
NaNs are propagated (no imputation). Output: dates x instruments float frame.
"""
import numpy as np
import pandas as pd


def _xs_residual(y: pd.DataFrame, X: list[pd.DataFrame]) -> pd.DataFrame:
    """Per-day cross-sectional OLS residual of y on columns in X (NaN-aware)."""
    Y = y.to_numpy(dtype=float)
    cols = [x.to_numpy(dtype=float) for x in X]
    n, k = Y.shape[0], len(cols)
    Xm = np.stack(cols, axis=2)                       # n x inst x k
    ok = np.isfinite(Y)
    for j in range(k):
        ok &= np.isfinite(Xm[:, :, j])
    out = np.full_like(Y, np.nan)
    for t in range(n):
        m = ok[t]
        if m.sum() < 10 * (k + 1):
            continue
        yv = Y[t, m]
        Xd = np.column_stack([Xm[t, m, j] for j in range(k)])
        Xd = np.column_stack([np.ones(m.sum()), Xd])
        XtX = Xd.T @ Xd
        try:
            beta = np.linalg.solve(XtX, Xd.T @ yv)
        except np.linalg.LinAlgError:
            continue
        out[t, m] = yv - Xd @ beta
    return pd.DataFrame(out, index=y.index, columns=y.columns)


def compute(data: dict) -> pd.DataFrame:
    close = data["hfq_close"]
    amount = data["amount"]
    tradable = data["tradable"]

    # --- raw liquidity instability: std of daily log-changes in dollar volume
    log_amt = np.log(amount.where(amount > 0))
    dlog = log_amt.diff()
    instab = dlog.rolling(5, min_periods=4).std()

    # --- benchmarks for orthogonalization
    ret1 = np.log(close).diff()
    vol20 = ret1.rolling(20, min_periods=15).std()
    rev5 = close / close.shift(5) - 1.0

    # --- incremental signal: residual after removing reversal & volatility
    resid = _xs_residual(instab, [rev5, vol20])

    # --- membership / tradability mask (NaN-safe, no imputation)
    mask = (tradable > 0) & (data["in_csi500"] > 0)
    out = resid.where(mask)
    out = out.astype(float)
    assert out.index.equals(close.index) and out.columns.equals(close.columns)
    return out

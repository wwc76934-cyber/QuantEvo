"""LIQ-INST: instability of trading liquidity, residualized vs volatility & reversal.

Factor = cross-sectional residual of a liquidity-instability measure on
(20d return volatility, past 5d return). High residual = erratic dollar volume
not explained by price volatility/reversal. Expected RankIC sign: negative (-1).
"""
import numpy as np
import pandas as pd


def compute(data):
    close = data["hfq_close"]
    amount = data["amount"]
    tradable = data["tradable"]

    ok = amount.notna() & close.notna()
    if tradable is not None:
        ok = ok & (tradable.fillna(0) > 0)

    # --- liquidity instability: mean |Δ log amount| over past 5 days ---
    logamt = np.log(amount.where(amount > 0))
    dlog = logamt.diff()
    instab = dlog.abs().rolling(5, min_periods=3).mean()

    # --- basic controls ---
    ret1 = close.pct_change(fill_method=None)
    vol20 = ret1.rolling(20, min_periods=10).std()
    rev5 = close.pct_change(5, fill_method=None)

    Y = instab.where(ok)
    X = pd.concat([vol20, rev5], axis=1, keys=["vol", "rev"]).where(
        pd.concat([ok, ok], axis=1, keys=["vol", "rev"])
    )

    yv = Y.values
    xv = np.stack([X["vol"].values, X["rev"].values], axis=2)  # dates x inst x 2
    resid = np.full(yv.shape, np.nan)

    n_dates, n_inst = yv.shape
    for i in range(n_dates):
        y = yv[i]
        xs = xv[i]
        m = np.isfinite(y) & np.isfinite(xs).all(axis=1)
        n = int(m.sum())
        if n < 60:
            continue
        yy = y[m]
        A = np.column_stack([np.ones(n), xs[m]])
        # guard: drop control cols with ~zero variance
        if np.linalg.matrix_rank(A) < 3:
            continue
        beta, *_ = np.linalg.lstsq(A, yy, rcond=None)
        r = yy - A @ beta
        # rank-preserving winsorization of extreme residuals (robustness)
        hi, lo = np.quantile(r, 0.995), np.quantile(r, 0.005)
        r = np.clip(r, lo, hi)
        idx = np.where(m)[0]
        resid[i, idx] = r

    return pd.DataFrame(resid, index=close.index, columns=close.columns)

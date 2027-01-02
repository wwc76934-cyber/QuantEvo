"""Incremental liquidity-instability factor (residualized, leak-free).

Signal: cross-sectional component of liquidity instability orthogonal to
standard controls (10d return volatility vol10, 5d reversal ret5).
Raw instability = average of cross-sectional z-scores of
  - 10d volatility of log(amount)          (lam10)
  - 20d coefficient of variation of amount (acv20)
Residualization: per-date OLS of liq on [1, z(vol10), z(ret5)]; output residual.
Assigned direction: -1 (higher residual instability -> LOWER 5-day returns).

All inputs use information up to and including day t only; the evaluation
horizon starts at open(t+1), so there is no look-ahead. No imputation: any
missing amount/close propagates to NaN. Pure pandas/numpy; no file access.
"""

import numpy as np
import pandas as pd


def _zscore(df):
    mu = df.mean(axis=1)
    sd = df.std(axis=1)
    z = df.sub(mu, axis=0).div(sd.where(sd > 0), axis=0)
    return z.astype(float)


def compute(data):
    close = data["hfq_close"]
    amount = data["amount"]

    # Controls (backward-looking from t)
    ret1 = close / close.shift(1) - 1.0
    vol10 = ret1.rolling(10, min_periods=8).std()
    ret5 = close / close.shift(5) - 1.0

    # Liquidity instability measures (backward-looking from t)
    pos_amt = amount.where(amount > 0)
    log_amt = np.log(pos_amt.astype(float))
    lam10 = log_amt.rolling(10, min_periods=8).std()
    a20m = pos_amt.rolling(20, min_periods=15).mean()
    a20s = pos_amt.rolling(20, min_periods=15).std()
    acv20 = a20s / a20m.where(a20m > 0)

    liq = (0.5 * _zscore(lam10) + 0.5 * _zscore(acv20)).astype(float)

    zv = _zscore(vol10)
    zr = _zscore(ret5)

    idx = liq.index
    cols = liq.columns
    out = np.full((len(idx), len(cols)), np.nan, dtype=float)

    liq_arr = liq.to_numpy(dtype=float)
    vol_arr = zv.reindex(index=idx, columns=cols).to_numpy(dtype=float)
    ret_arr = zr.reindex(index=idx, columns=cols).to_numpy(dtype=float)

    for i in range(len(idx)):
        l = liq_arr[i]
        v = vol_arr[i]
        r = ret_arr[i]
        m = np.isfinite(l) & np.isfinite(v) & np.isfinite(r)
        n = int(m.sum())
        if n < 30:
            continue
        lm = l[m]
        vm = v[m]
        rm = r[m]
        sx = float(vm.sum())
        sr = float(rm.sum())
        svv = float((vm * vm).sum())
        srr = float((rm * rm).sum())
        svr = float((vm * rm).sum())
        sl = float(lm.sum())
        slv = float((lm * vm).sum())
        slr = float((lm * rm).sum())
        A = np.array(
            [
                [float(n), sx, sr],
                [sx, svv, svr],
                [sr, svr, srr],
            ],
            dtype=float,
        )
        b = np.array([sl, slv, slr], dtype=float)
        try:
            beta = np.linalg.solve(A, b)
        except np.linalg.LinAlgError:
            continue
        pred = beta[0] + beta[1] * vm + beta[2] * rm
        out[i, m] = lm - pred

    return pd.DataFrame(out, index=idx, columns=cols)

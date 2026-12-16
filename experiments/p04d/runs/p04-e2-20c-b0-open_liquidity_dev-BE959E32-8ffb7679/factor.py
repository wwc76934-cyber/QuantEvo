"""Daily instability-of-liquidity factor, orthogonalized to volatility and reversal.

Raw signal: trailing 10-day standard deviation of log Amihud illiquidity,
    lam_t = log1p(|ret_t| / amount_t),
i.e. day-to-day dispersion of price impact per unit of traded value.
Controls: trailing 10-day return volatility and 5-day past return (reversal).
Final factor: per-day cross-sectional OLS residual of the raw signal on
[1, volatility, reversal] -> pure incremental liquidity-instability signal.
No imputation: any NaN input propagates to NaN output.

Diagnostics are written to /workspace/diag.txt by _diag() (disabled by default
via DIAG=0 so that evaluate.py runs stay pure).
"""

import os
import numpy as np
import pandas as pd

WINDOW = 10
REV_WIN = 5
DIAG = os.environ.get("DIAG", "0") == "1"


def _diag(msg):
    if DIAG:
        with open("/workspace/diag.txt", "a") as fh:
            fh.write(msg + "\n")


def _xs_residual(y, X):
    """Cross-sectional OLS residual of y on columns of X (with intercept), day by day.

    X is a 3-D stack (n_days, n_stk, k_preds) so no column-label duplication arises.
    """
    Y = np.asarray(y, dtype=float)
    n_days, n_stk = Y.shape
    Xv = np.asarray(X, dtype=float)
    out = np.full(Y.shape, np.nan, dtype=float)
    for i in range(n_days):
        yy = Y[i]
        ok = np.isfinite(yy) & np.isfinite(Xv[i]).all(axis=-1)
        k = int(ok.sum())
        if k < 30:
            continue
        Xd = np.column_stack([np.ones(k), Xv[i][ok]])
        try:
            beta = np.linalg.lstsq(Xd, yy[ok], rcond=None)[0]
        except Exception:
            continue
        out[i, ok] = yy[ok] - Xd @ beta
    return pd.DataFrame(out, index=y.index, columns=y.columns)


def compute(data: dict) -> pd.DataFrame:
    close = data["hfq_close"]
    amount = data["amount"]

    _diag("close %s %s | amount %s %s" % (close.shape, list(close.axes[0])[:1] + list(close.axes[0])[-1:], amount.shape, str(amount.to_numpy().dtype)))
    _diag("close nan%%=%.3f amount nan%%=%.3f amount<=0%%=%.3f" % (
        np.mean(np.isnan(np.asarray(close, dtype=float))),
        np.mean(np.isnan(np.asarray(amount, dtype=float))),
        np.mean(np.asarray(amount, dtype=float) <= 0)))

    ret = close / close.shift(1) - 1.0
    _diag("ret nan%%=%.3f" % np.mean(np.isnan(np.asarray(ret, dtype=float))))

    # Amihud-style price impact per yuan of traded value; log to tame scale.
    amihud = ret.abs() / amount.replace(0, np.nan)
    lam = np.log1p(amihud)
    _diag("lam finite=%d" % int(np.isfinite(np.asarray(lam, dtype=float)).sum()))

    # Raw liquidity instability: dispersion of daily price impact over trailing window.
    instab = lam.rolling(WINDOW, min_periods=6).std()
    vola = ret.rolling(WINDOW, min_periods=6).std()
    rev = close / close.shift(REV_WIN) - 1.0
    _diag("instab finite=%d vola finite=%d rev finite=%d" % (
        int(np.isfinite(np.asarray(instab, dtype=float)).sum()),
        int(np.isfinite(np.asarray(vola, dtype=float)).sum()),
        int(np.isfinite(np.asarray(rev, dtype=float)).sum())))

    # The panel is pre-filtered (inactive observations are NaN); NaN propagates.
    X = np.stack([np.asarray(vola, dtype=float), np.asarray(rev, dtype=float)], axis=-1)
    resid = _xs_residual(instab, X)
    _diag("resid finite=%d of %s" % (int(np.isfinite(np.asarray(resid, dtype=float)).sum()), str(resid.shape)))
    return resid

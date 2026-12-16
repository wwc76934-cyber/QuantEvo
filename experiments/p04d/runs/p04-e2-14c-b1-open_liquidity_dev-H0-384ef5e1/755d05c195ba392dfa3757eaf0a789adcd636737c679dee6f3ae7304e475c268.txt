"""Liquidity-instability factor (pre-registered in notes.md).

Signal: 20-day rolling std of daily log Amihud price impact (|ret|/amount),
orthogonalized each day against past 20d return volatility and past 5d return
(reversal). Higher value = more unstable liquidity. Expected direction: -1.
"""
import numpy as np
import pandas as pd


def compute(data):
    close = data["hfq_close"]
    amount = data["amount"]

    ret = close.pct_change(fill_method=None)

    # Daily Amihud price impact, log-scaled (scale constant irrelevant for
    # cross-sectional ranks / std). ret==0 maps to log(1e-12), finite.
    amihud = ret.abs() * 1e6 / amount
    lam = np.log(amihud + 1e-12)

    # Liquidity instability: time-series vol of price impact over ~1 month.
    instab = lam.rolling(20, min_periods=10).std()

    # Controls: basic volatility and short-term reversal.
    vol20 = ret.rolling(20, min_periods=10).std()
    rev5 = close / close.shift(5) - 1.0

    # Daily cross-sectional OLS residual of instab on [1, vol20, rev5].
    df = pd.DataFrame({"y": instab.stack(), "c1": vol20.stack(), "c2": rev5.stack()})

    def resid(g):
        if len(g) < 30:
            return pd.Series(np.nan, index=g.index)
        X = np.column_stack([np.ones(len(g)), g["c1"].values, g["c2"].values])
        y = g["y"].values
        ok = np.isfinite(X).all(1) & np.isfinite(y)
        out = np.full(len(g), np.nan)
        if ok.sum() >= 30:
            beta, *_ = np.linalg.lstsq(X[ok], y[ok], rcond=None)
            out[ok] = y[ok] - X[ok] @ beta
        return pd.Series(out, index=g.index)

    res = df.groupby(level=0, group_keys=False).apply(resid)
    factor = res.unstack()[close.columns].reindex(index=close.index, columns=close.columns)
    return factor.replace([np.inf, -np.inf], np.nan)

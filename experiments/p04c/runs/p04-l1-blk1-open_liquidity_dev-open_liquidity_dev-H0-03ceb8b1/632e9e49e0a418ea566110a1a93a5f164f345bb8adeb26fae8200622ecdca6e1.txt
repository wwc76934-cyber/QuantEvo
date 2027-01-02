import numpy as np
import pandas as pd


def _rank_df(df):
    return df.rank(axis=1)


def _xs_residual(y, controls, min_obs=10):
    """Cross-sectional OLS residual of y on controls, row by row (per date).
    y, controls: DataFrames with identical axes. Returns DataFrame of residuals."""
    out = pd.DataFrame(np.nan, index=y.index, columns=y.columns, dtype=float)
    Y = y.to_numpy(dtype=float)
    Cs = [c.to_numpy(dtype=float) for c in controls]
    n_dates = Y.shape[0]
    for i in range(n_dates):
        yv = Y[i]
        masks = [np.isfinite(yv)]
        for C in Cs:
            masks.append(np.isfinite(C[i]))
        m = masks[0]
        for mk in masks[1:]:
            m &= mk
        if m.sum() < min_obs:
            continue
        X = np.column_stack([np.ones(m.sum())] + [C[i][m] for C in Cs])
        try:
            beta, *_ = np.linalg.lstsq(X, yv[m], rcond=None)
        except np.linalg.LinAlgError:
            continue
        resid = yv[m] - X @ beta
        out.iloc[i, np.where(m)[0]] = resid
    return out


def compute(data):
    close = data["hfq_close"]
    amount = data["amount"]

    # --- liquidity instability: burst of churn in traded value vs own norm ---
    la = np.log(amount.where(amount > 0))
    dla = la.diff()
    s5 = dla.abs().rolling(5, min_periods=4).mean()
    s60 = dla.abs().rolling(60, min_periods=40).mean()
    lis_raw = s5 / (s60 + 0.25)

    # --- basic controls ---
    rets = close.pct_change()
    vol5 = rets.rolling(5, min_periods=4).std()          # volatility
    rev5 = close / close.shift(5) - 1.0                  # reversal (past return)

    # --- incremental form: residualize ranks of LIS vs ranks of controls ---
    lis_r = _rank_df(lis_raw)
    vol_r = _rank_df(vol5)
    rev_r = _rank_df(rev5)
    resid = _xs_residual(lis_r, [vol_r, rev_r])

    out = resid.astype(float)
    assert out.index.equals(close.index) and out.columns.equals(close.columns)
    return out

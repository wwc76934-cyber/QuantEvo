import numpy as np
import pandas as pd


def _xrank(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional percentile ranks per date."""
    return df.rank(axis=1, pct=True)


def _residualize(y: pd.DataFrame, X: list) -> pd.DataFrame:
    """Per-date OLS residual of y on columns in X (all same axes), rank space."""
    out = pd.DataFrame(np.nan, index=y.index, columns=y.columns)
    yv = y.values
    Xv = np.stack([x.values for x in X], axis=2)  # dates x instruments x k
    for i in range(yv.shape[0]):
        yi = yv[i]
        Xi = Xv[i]
        ok = np.isfinite(yi) & np.isfinite(Xi).all(axis=1)
        n = ok.sum()
        if n < 30:
            continue
        A = np.column_stack([np.ones(n), Xi[ok]])
        try:
            beta, *_ = np.linalg.lstsq(A, yi[ok], rcond=None)
            out.iloc[i, np.where(ok)[0]] = yi[ok] - A @ beta
        except np.linalg.LinAlgError:
            continue
    return out


def compute(data: dict) -> pd.DataFrame:
    close = data["hfq_close"]
    amount = data["amount"]

    # --- liquidity instability: 10d std of daily changes in log traded value ---
    log_amt = np.log(amount.where(amount > 0))
    dlog = log_amt.diff()
    # Hypothesis #2: downside (contraction-day) liquidity instability.
    down = dlog.where(dlog < 0)
    instab = down.rolling(10, min_periods=2).std()

    # --- controls: reversal (past 5d return) and volatility (10d std of daily returns) ---
    ret = close.pct_change(fill_method=None)
    reversal = close.pct_change(5, fill_method=None)
    vol = ret.rolling(10, min_periods=6).std()

    y = _xrank(instab)
    X = [_xrank(reversal), _xrank(vol)]

    resid = _residualize(y, X)

    # keep NaN exactly where the raw instability measure is NaN (no imputation)
    resid = resid.where(instab.notna())
    return resid

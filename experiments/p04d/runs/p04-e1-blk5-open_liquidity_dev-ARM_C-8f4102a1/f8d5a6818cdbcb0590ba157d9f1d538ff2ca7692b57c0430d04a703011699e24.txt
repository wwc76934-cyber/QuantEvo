import numpy as np
import pandas as pd


def compute(data):
    """Daily liquidity-instability factor (residualized).

    liq_cv = 20d coefficient of variation of daily amount (liquidity instability).
    Residualized each day against 20d return volatility (basic volatility) and
    past 5-day return (reversal), so the signal is incremental to both.

    Returns float DataFrame dates x instruments, NaN for gaps. No imputation.
    """
    amount = data["amount"]
    close = data["hfq_close"]
    tradable = data["tradable"]
    member = data["in_csi500"]

    # --- liquidity instability: CV of daily amount over trailing 20d ---
    roll_mean = amount.rolling(20, min_periods=10).mean()
    roll_std = amount.rolling(20, min_periods=10).std(ddof=1)
    liq_cv = roll_std / roll_mean.replace(0.0, np.nan)

    # --- controls ---
    ret = close.pct_change(fill_method=None)
    vol20 = ret.rolling(20, min_periods=10).std(ddof=1)
    rev5 = close.pct_change(5, fill_method=None)

    # --- tradability / membership mask ---
    mask = pd.DataFrame(
        (tradable.fillna(0.0) > 0) & (member.fillna(0.0) > 0),
        index=amount.index, columns=amount.columns,
    )

    liq_cv = liq_cv.where(mask)
    vol20 = vol20.where(mask)
    rev5 = rev5.where(mask)

    # --- daily cross-sectional residualization (OLS with intercept) ---
    y = liq_cv.to_numpy(dtype=float)
    x1 = vol20.to_numpy(dtype=float)
    x2 = rev5.to_numpy(dtype=float)

    resid = np.full(y.shape, np.nan)
    ok = ~(np.isnan(y) | np.isnan(x1) | np.isnan(x2))
    for i in range(y.shape[0]):
        sel = ok[i]
        n = sel.sum()
        if n < 30:
            continue
        yi = y[i, sel]
        xi = np.column_stack([np.ones(n), x1[i, sel], x2[i, sel]])
        # skip degenerate designs
        if np.linalg.matrix_rank(xi) < 3:
            continue
        beta, *_ = np.linalg.lstsq(xi, yi, rcond=None)
        resid[i, sel] = yi - xi @ beta

    out = pd.DataFrame(resid, index=amount.index, columns=amount.columns)
    return out.astype(float)

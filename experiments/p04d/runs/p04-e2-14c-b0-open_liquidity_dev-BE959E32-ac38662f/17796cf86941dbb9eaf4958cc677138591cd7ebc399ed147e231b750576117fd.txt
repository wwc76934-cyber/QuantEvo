import numpy as np
import pandas as pd


def compute(data):
    """LX: instability of trading liquidity (liquidity churn + spike intensity).

    Higher LX = day-to-day cash turnover is unstable / spiking vs own norm.
    Hypothesis: higher LX -> LOWER 5-day forward returns (direction -1).
    Returns float DataFrame dates x instruments, NaN where undefined. No imputation.
    """
    amount = data["amount"]
    idx = amount.index
    cols = amount.columns
    amt = amount.astype(float)

    with np.errstate(divide="ignore", invalid="ignore"):
        log_amt = np.log(amt.where(amt > 0))

    # --- component 1: churn = mean |Delta log turnover| over trailing 20d ---
    dlog = log_amt.diff()
    valid_pair = dlog.notna()
    churn = dlog.where(valid_pair).rolling(20, min_periods=12).mean()

    # --- component 2: spike intensity = frac of last 20d with amount > 3x own
    # median over t-59..t-20 (excludes the spike window itself) ---
    base_med = (
        log_amt.shift(20).rolling(40, min_periods=30).median().pipe(np.exp)
    )
    spike_flag = (amt > 3.0 * base_med).astype(float)
    spike_flag = spike_flag.where(amt.notna() & base_med.notna())
    spike = spike_flag.rolling(20, min_periods=12).mean()

    # --- cross-sectional z-scores per day (only where component defined) ---
    def zscore(df):
        m = df.mean(axis=1)
        s = df.std(axis=1, ddof=0)
        return df.sub(m, axis=0).div(s.replace(0.0, np.nan), axis=0)

    zc = zscore(churn)
    zs = zscore(spike)
    lx = 0.5 * zc + 0.5 * zs

    lx = lx.where(np.isfinite(lx))
    lx = lx.reindex(index=idx, columns=cols).astype(float)
    return lx

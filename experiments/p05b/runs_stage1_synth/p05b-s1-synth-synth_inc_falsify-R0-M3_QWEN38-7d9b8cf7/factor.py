import numpy as np
import pandas as pd


def _surge20(volume: pd.DataFrame) -> pd.DataFrame:
    """Trailing 20-day mean volume vs preceding non-overlapping 60-day mean
    volume (log ratio). Causal: uses only data up to and including date t."""
    vol20 = volume.rolling(20, min_periods=20).mean()
    base60 = volume.rolling(60, min_periods=60).mean().shift(20)
    vol20 = vol20.where(vol20 > 0)
    base60 = base60.where(base60 > 0)
    return np.log(vol20) - np.log(base60)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """20-day volume surge, cross-sectionally residualized on low_turn60 and
    vol10 (the two named baseline controls).

    For each date t, regress surge20 on [1, low_turn60, vol10] cross-sectionally
    over the active universe and return the OLS residuals. This isolates the
    part of the volume-surge signal that is orthogonal to 60-day low turnover
    and 10-day volatility, i.e. the candidate *incremental* content.

    Controls (causal, per-date):
      low_turn60 = -mean(turn, 60d)          (higher = lower turnover)
      vol10      = std(10d daily close returns)

    Strictly causal: all inputs at date t use only data up to and including t.
    Masked to the active universe (in_csi500 == 1 & tradable == 1); inactive
    cells are NaN.
    """
    volume = d["volume"]
    turn = d["turn"]
    close = d["hfq_close"]
    in_csi500 = d["in_csi500"]
    tradable = d["tradable"]

    surge = _surge20(volume)

    low_turn60 = -turn.rolling(60, min_periods=60).mean()
    vol10 = close.pct_change().rolling(10, min_periods=10).std()

    active = (in_csi500 == 1) & (tradable == 1)

    y = surge.where(active)
    x1 = low_turn60.where(active)
    x2 = vol10.where(active)

    resid = pd.DataFrame(np.nan, index=surge.index, columns=surge.columns, dtype=float)

    for dt in surge.index:
        yv = y.loc[dt]
        xv1 = x1.loc[dt]
        xv2 = x2.loc[dt]
        mask = yv.notna() & xv1.notna() & xv2.notna()
        if int(mask.sum()) < 10:
            continue
        yv = yv[mask].to_numpy(dtype=float)
        X = np.column_stack([np.ones(int(mask.sum())),
                             xv1[mask].to_numpy(dtype=float),
                             xv2[mask].to_numpy(dtype=float)])
        beta, *_ = np.linalg.lstsq(X, yv, rcond=None)
        resid.loc[dt, mask] = yv - X @ beta

    return resid
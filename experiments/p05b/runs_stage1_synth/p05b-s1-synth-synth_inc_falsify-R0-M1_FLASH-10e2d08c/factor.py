import numpy as np
import pandas as pd

EPS = 1e-9


def _cs_zscore(df: pd.DataFrame, mask: pd.DataFrame) -> pd.DataFrame:
    x = df.where(mask)
    mu = x.mean(axis=1)
    sd = x.std(axis=1, ddof=0)
    return x.sub(mu, axis=0).div(sd.replace(0, np.nan), axis=0)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """v2: 20-day volume surge, cross-sectionally residualized vs turn60 & vol10.

    Steps (all causal, same-date cross-sections only):
      1. surge20 = log(mean(turn, 20d) / mean(turn, t-79..t-20) + EPS)   [rolling]
      2. turn60  = mean(turn, 60d)            (proxy for low_turn60 control)
      3. vol10   = std(daily close-to-close ret, 10d)  (proxy for vol10 control)
      4. Per date: z-score all three on the valid universe, then OLS residual of
         surge ~ 1 + turn60 + vol10. Residual = orthogonalized surge.
    """
    turn = d["turn"]
    close = d["hfq_close"]
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    recent = turn.rolling(20, min_periods=15).mean()
    prior = turn.shift(20).rolling(60, min_periods=40).mean()
    surge = np.log(recent / (prior.abs() + EPS) + EPS)

    turn60 = turn.rolling(60, min_periods=40).mean()
    ret = close.pct_change(fill_method=None)
    vol10 = ret.rolling(10, min_periods=7).std(ddof=0)

    zs = _cs_zscore(surge, univ)
    zt = _cs_zscore(turn60, univ)
    zv = _cs_zscore(vol10, univ)

    # Cross-sectional OLS residual: surge_resid = zs - (b_t*zt + b_v*zv + a)
    # Solved per-row with valid-cell masking.
    out = pd.DataFrame(np.nan, index=zs.index, columns=zs.columns)
    Z = pd.concat([zt, zv], axis=1)  # columns stacked: (dates, 2*stocks)
    for i in zs.index:
        y = zs.loc[i].values.astype(float)
        x1 = zt.loc[i].values.astype(float)
        x2 = zv.loc[i].values.astype(float)
        ok = np.isfinite(y) & np.isfinite(x1) & np.isfinite(x2)
        if ok.sum() < 10:
            continue
        X = np.column_stack([np.ones(ok.sum()), x1[ok], x2[ok]])
        yv = y[ok]
        beta, *_ = np.linalg.lstsq(X, yv, rcond=None)
        resid = yv - X @ beta
        out.loc[i, zs.columns[ok]] = resid

    return out.where(univ)

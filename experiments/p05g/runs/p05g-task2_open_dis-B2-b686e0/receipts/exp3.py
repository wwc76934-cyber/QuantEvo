"""H2: Volatility/beta/size/turnover-neutralized Value x Quality composite.

Step 1: build the H1 fundamental score (cheapness + quality), per-date
        cross-sectional winsorized z-scores.
Step 2: per-date cross-sectional OLS residual of that score on the risk block
        [log(vol10), log(beta60), log(float_mv), log(turn60)] (all causal,
        trailing windows only), so the factor is the *idiosyncratic*
        fundamental-value component rather than a repackaged low-vol bet.

Strictly causal: all transforms are per-date cross-sectional or trailing.
"""
import numpy as np
import pandas as pd


def _winsor_z(df: pd.DataFrame, lo=0.01, hi=0.99) -> pd.DataFrame:
    q = df.quantile([lo, hi], axis=1).T
    lo_v = q[lo].values[:, None]
    hi_v = q[hi].values[:, None]
    x = df.values.copy()
    x = np.where(np.isnan(x), np.nan, np.clip(x, lo_v, hi_v))
    mu = np.nanmean(x, axis=1, keepdims=True)
    sd = np.nanstd(x, axis=1, keepdims=True)
    sd = np.where(sd == 0, np.nan, sd)
    return pd.DataFrame((x - mu) / sd, index=df.index, columns=df.columns)


def _cs_resid(y: pd.DataFrame, X: list) -> pd.DataFrame:
    """Per-date cross-sectional OLS residual of y on X (causal, row-wise)."""
    Y = y.values
    Xs = np.stack([x.values for x in X], axis=2)  # (T, N, K)
    out = np.full_like(Y, np.nan, dtype=float)
    for t in range(Y.shape[0]):
        yv = Y[t]
        xv = Xs[t]
        m = np.isfinite(yv) & np.all(np.isfinite(xv), axis=1)
        if m.sum() < 20:
            continue
        A = np.column_stack([np.ones(m.sum()), xv[m]])
        try:
            beta, *_ = np.linalg.lstsq(A, yv[m], rcond=None)
        except np.linalg.LinAlgError:
            continue
        out[t, m] = yv[m] - A @ beta
    return pd.DataFrame(out, index=y.index, columns=y.columns)


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    in_u = d["in_csi500"].fillna(0) == 1
    trad = d["tradable"].fillna(0) == 1
    active = in_u & trad

    def pos(x):
        return x.where(x > 0)

    # --- H1 fundamental score ---
    parts = [
        -np.log(pos(d["pe_ttm"])),
        -np.log(pos(d["pb_mrq"])),
        -np.log(pos(d["ps_ttm"])),
        d["roe"],
        d["gross_margin"],
        d["np_yoy"],
        d["cfo_per_share"],
    ]
    zs = [_winsor_z(p.where(active)) for p in parts]
    score = sum(zs) / len(zs)
    cnt = sum(p.where(active).notna().astype(float) for p in parts)
    score = score.where(active & (cnt >= 3))

    # --- risk block (trailing, causal) ---
    ret = close.pct_change()
    vol10 = ret.rolling(10, min_periods=5).std()
    mkt = ret.mean(axis=1)
    beta60 = ret.rolling(60, min_periods=30).cov(mkt).div(
        mkt.rolling(60, min_periods=30).var(), axis=0
    )
    turn60 = d["turn"].rolling(60, min_periods=20).mean()
    fmv = d["float_mv"]

    def lg(x):
        return np.log(x.where(x > 0))

    X = [_winsor_z(lg(vol10).where(active)),
         _winsor_z(beta60.where(active)),
         _winsor_z(lg(fmv).where(active)),
         _winsor_z(lg(turn60).where(active))]

    resid = _cs_resid(score, X)
    resid = resid.where(active)
    return resid

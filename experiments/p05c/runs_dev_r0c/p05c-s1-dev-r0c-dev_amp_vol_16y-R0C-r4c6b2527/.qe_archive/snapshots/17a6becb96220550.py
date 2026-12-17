# factor.py — dev_amp_vol_16y (Tier 2)
# Hypothesis: LOWER 20-day mean intraday amplitude -(high-low)/close predicts
# HIGHER 5-day forward returns (direction +1). Strictly causal: rolling mean over
# past 20 sessions only; neutralization is same-date cross-sectional (no lookahead).
import numpy as np
import pandas as pd

VARIANT = "neutral"  # "raw" | "neutral" (industry + log-size neutralized)
WINDOW = 20


def _amp20(d: dict) -> pd.DataFrame:
    """-MA20 of (hfq_high - hfq_low)/hfq_close, masked to the active universe."""
    high, low, close = d["hfq_high"], d["hfq_low"], d["hfq_close"]
    amp = (high - low) / close
    amp = amp.where((close > 0) & (high > 0) & (low > 0) & (high >= low))
    ma = amp.rolling(WINDOW, min_periods=WINDOW // 2).mean()
    f = -ma
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return f.where(mask)


def _ind_size_residual(f: pd.DataFrame, d: dict) -> pd.DataFrame:
    """Same-date cross-sectional FWL residual of f on industry dummies + log(float_mv).

    Causal: uses only each date's own cross-section (no time-series pooling, no
    future data). Cells outside the valid universe stay NaN.
    """
    mv = np.log(d["float_mv"].where(d["float_mv"] > 0))
    ind = d["industry_id"]
    F = f.to_numpy(dtype=np.float64)
    X = mv.to_numpy(dtype=np.float64)
    I = ind.to_numpy(dtype=np.float64)
    valid = ~np.isnan(F) & ~np.isnan(X) & ~np.isnan(I)
    Fv = np.where(valid, F, 0.0)
    Xv = np.where(valid, X, 0.0)
    V = valid.astype(np.float64)

    # Industry fixed effects via within transformation (per-date group demeaning).
    # Done strictly row-by-row so each date's output depends only on that date's
    # own cross-section (bitwise-stable under panel truncation).
    Fd, Xd = Fv.copy(), Xv.copy()
    for t in range(F.shape[0]):
        v = valid[t]
        if not v.any():
            continue
        ft, xt, it = Fv[t, v], Xv[t, v], I[t, v]
        for k in np.unique(it):
            m = it == k
            if m.sum() > 0:
                ft = ft - ft[m].mean() * m
                xt = xt - xt[m].mean() * m
        Fd[t, v], Xd[t, v] = ft, xt

    # Residualize on within-industry log size.
    sxx = (Xd * Xd).sum(axis=1)
    sxy = (Xd * Fd).sum(axis=1)
    beta = np.where(sxx > 1e-12, sxy / np.where(sxx > 1e-12, sxx, 1.0), 0.0)
    resid = Fd - beta[:, None] * Xd
    out = pd.DataFrame(resid, index=f.index, columns=f.columns)
    return out.where(valid)


def compute(d: dict) -> pd.DataFrame:
    f = _amp20(d)
    if VARIANT == "neutral":
        f = _ind_size_residual(f, d)
    return f

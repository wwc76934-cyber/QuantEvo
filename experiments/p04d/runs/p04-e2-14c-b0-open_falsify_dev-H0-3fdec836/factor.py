import os
import numpy as np
import pandas as pd


def _xs_z(df):
    """Cross-sectional z-score per row (date), NaN-aware."""
    m = df.mean(axis=1)
    s = df.std(axis=1)
    return df.sub(m, axis=0).div(s.replace(0, np.nan), axis=0)


def _xs_residual(y, controls):
    """Per-date OLS residual of y on columns of controls (each wide frames)."""
    dates = y.index
    out = pd.DataFrame(np.nan, index=y.index, columns=y.columns)
    Xs = [c.reindex(index=y.index, columns=y.columns) for c in controls]
    for i, dt in enumerate(dates):
        yv = y.iloc[i].to_numpy(dtype=float)
        mask = np.isfinite(yv)
        for c in Xs:
            mask &= np.isfinite(c.iloc[i].to_numpy(dtype=float))
        if mask.sum() < 30:
            continue
        cols = [np.ones(mask.sum())] + [c.iloc[i].to_numpy(dtype=float)[mask] for c in Xs]
        X = np.column_stack(cols)
        yy = yv[mask]
        beta, *_ = np.linalg.lstsq(X, yy, rcond=None)
        resid = yy - X @ beta
        out.iloc[i, np.where(mask)[0]] = resid
    return out


def compute(data):
    close = data['hfq_close']
    amount = data['amount']

    # --- liquidity instability block ---
    log_amt = np.log(amount.where(amount > 0))
    liq10 = log_amt.rolling(10, min_periods=7).std()          # 10d log-amount vol
    m20 = amount.rolling(20, min_periods=12).mean()
    s20 = amount.rolling(20, min_periods=12).std()
    cv20 = s20 / m20.where(m20 > 0)                            # 20d amount CV
    liq_raw = 0.5 * _xs_z(liq10) + 0.5 * _xs_z(cv20)           # composite instability

    # --- controls (standard factors) ---
    ret1 = close / close.shift(1) - 1
    vol10 = ret1.rolling(10, min_periods=7).std()              # 10d return vol
    ret5 = close / close.shift(5) - 1                          # 5d reversal

    # --- leak-free residualization: liq instability orthogonal to vol10, ret5 ---
    resid = _xs_residual(liq_raw, [vol10, ret5])

    # final signal: cross-sectional z of residual; higher = excess instability
    # final signal: cross-sectional z of residual; higher = excess instability
    sig = _xs_z(resid)

    # mask to tradable & CSI500 membership, no imputation
    ok = data['tradable'].reindex_like(sig).fillna(0) > 0
    ok &= data['in_csi500'].reindex_like(sig).fillna(0) > 0
    sig = sig.where(ok)
    sig = sig.astype(float)
    return sig

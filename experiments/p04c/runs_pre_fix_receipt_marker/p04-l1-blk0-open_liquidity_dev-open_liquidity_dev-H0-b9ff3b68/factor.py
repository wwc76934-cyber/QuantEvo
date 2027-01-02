import numpy as np
import pandas as pd


def _num(df):
    return df.apply(pd.to_numeric, errors="coerce")


def _xrank_z(df):
    """Cross-sectional percentile rank -> z-score, per row (date)."""
    r = df.rank(axis=1, pct=True)
    mu = r.mean(axis=1)
    sd = r.std(axis=1)
    return r.sub(mu, axis=0).div(sd.replace(0, np.nan), axis=0)


def _residualize(y, X):
    """Per-row OLS residual of y on columns of X (dict of DataFrames), row-wise."""
    masks = y.notna()
    for v in X.values():
        masks = masks & v.notna()
    out = pd.DataFrame(np.nan, index=y.index, columns=y.columns)
    idx = masks.sum(axis=1)
    rows = idx[idx >= 100].index
    if len(rows) == 0:
        return out
    yv = y.loc[rows].where(masks.loc[rows]).to_numpy(dtype=float)
    Xv = np.column_stack(
        [np.ones(len(rows))]
        + [v.loc[rows].where(masks.loc[rows]).to_numpy(dtype=float) for v in X.values()]
    )
    ok = ~np.isnan(yv).any(axis=1) & ~np.isnan(Xv).any(axis=1)
    if ok.sum() < 100:
        return out
    beta, *_ = np.linalg.lstsq(Xv[ok], yv[ok], rcond=None)
    fit = Xv @ beta
    res = yv - fit
    out.loc[rows] = np.where(ok[:, None], res, np.nan)
    return out


def _usable_positive(df):
    """True if df has any numeric positive values (else treat filter as no-op)."""
    try:
        v = _num(df)
        return bool((v > 0).any().any())
    except Exception:
        return False


def compute(data):
    close = _num(data["hfq_close"])
    amount = _num(data["amount"])
    tradable = _num(data["tradable"])
    member = _num(data["in_csi500"])

    # daily log change in dollar volume (liquidity flow instability)
    logA = np.log(amount.where(amount > 0))
    dlogA = logA.diff()
    li_raw = dlogA.rolling(21, min_periods=12).std()

    # controls: reversal (5d) and return volatility (21d)
    ret1 = close.pct_change(fill_method=None)
    rev5 = close.pct_change(5, fill_method=None)
    vol21 = ret1.rolling(21, min_periods=12).std()

    li_z = _xrank_z(li_raw)
    rev_z = _xrank_z(rev5)
    vol_z = _xrank_z(vol21)

    # residual LI: orthogonal to reversal + volatility (incremental signal)
    li_res = _residualize(li_z, {"rev": rev_z, "vol": vol_z})
    # fallback: if residualization produced nothing usable, use raw z
    if li_res.notna().sum().sum() < 100:
        li_res = li_z

    mask = li_res.notna()
    if _usable_positive(member):
        mask = mask & (member > 0)
    if _usable_positive(tradable):
        mask = mask & (tradable > 0)
    return li_res.where(mask).astype(float)

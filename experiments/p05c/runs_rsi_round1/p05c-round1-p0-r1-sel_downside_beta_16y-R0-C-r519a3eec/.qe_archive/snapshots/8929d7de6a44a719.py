import numpy as np
import pandas as pd


def _cross_demean(factor: pd.DataFrame, group: pd.DataFrame) -> pd.DataFrame:
    """Per-date demeaning of factor within groups (causal: same-date CS op)."""
    fv = factor.to_numpy(dtype=float)
    gv = group.to_numpy(dtype=float)
    out = np.full_like(fv, np.nan)
    valid = ~np.isnan(fv) & ~np.isnan(gv)
    codes = np.unique(gv[valid])
    codes = codes[~np.isnan(codes)] if np.isnan(codes).any() else codes
    gmap = {c: i for i, c in enumerate(codes)}
    gi = np.full_like(gv, -1.0)
    for c, i in gmap.items():
        gi[gv == c] = i
    gi = gi.astype(int)
    n_g = len(codes)
    for t in range(fv.shape[0]):
        row_f = fv[t]
        row_g = gi[t]
        m = valid[t]
        if not m.any():
            continue
        sums = np.bincount(row_g[m], weights=row_f[m], minlength=n_g)
        cnts = np.bincount(row_g[m], minlength=n_g)
        means = np.where(cnts > 0, sums / np.maximum(cnts, 1), 0.0)
        out[t, m] = row_f[m] - means[row_g[m]]
    return pd.DataFrame(out, index=factor.index, columns=factor.columns)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """v2: Industry/size-neutralized 60d downside semi-volatility, negated.

    Step 1: dsemivol60 = std of negative daily returns over trailing 60d
            (min 10 negative obs); factor = -dsemivol60.
    Step 2: cross-sectionally demean within PIT industry_id groups.
    Step 3: cross-sectionally demean within log_float_mv quintiles.
    Strictly causal (same-date cross-sectional operations only).
    """
    close = d["hfq_close"]
    ret = close.pct_change(fill_method=None)
    neg = ret.where(ret < 0.0)
    dsemivol = neg.rolling(60, min_periods=10).std()
    factor = -dsemivol

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    factor = factor.where(mask)

    # Industry neutralization (per-date demean within industry_id)
    factor = _cross_demean(factor, d["industry_id"] * mask.astype(float))

    # Size neutralization: demean within log_float_mv quintiles (per date)
    lfm = np.log(d["float_mv"].where(mask))
    # Causal per-date quintile bins via rank within date
    qcut = lfm.rank(axis=1, pct=True)
    quintile = np.ceil(qcut * 5).clip(1, 5)
    factor = _cross_demean(factor, quintile)

    return factor

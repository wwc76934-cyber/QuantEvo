import numpy as np
import pandas as pd


def _wide(d, name):
    return d[name].astype("float64")


def _ols_resid(y, x):
    """Cross-sectional OLS with intercept of y on x for one date (both 1-D float arrays)."""
    xm = x - x.mean()
    ym = y - y.mean()
    denom = float(np.dot(xm, xm))
    if denom <= 0.0:
        return ym
    beta = float(np.dot(xm, ym)) / denom
    return ym - beta * xm


def compute(d):
    close = _wide(d, "hfq_close")
    turn = _wide(d, "turn")
    mv = _wide(d, "float_mv")
    ind = d["industry_id"]
    trad = _wide(d, "tradable")
    in500 = _wide(d, "in_csi500")

    # --- primary: signed 5-day directional efficiency ratio of the close path ---
    net = close - close.shift(5)
    diffs = close.diff()
    path = sum(diffs.shift(k).abs() for k in range(5))
    er = net / path.where(path > 0)

    # --- nuisance (for common mask only; NOT removed from main) ---
    ret5 = close.pct_change(5, fill_method=None)
    low_turn60 = -turn.rolling(60, min_periods=60).mean()
    logret = np.log(close / close.shift(1))
    vol10 = logret.rolling(10, min_periods=10).std()
    size = np.log(mv.where(mv > 0))

    active = (in500 == 1) & (trad == 1)
    common = active & er.notna() & ret5.notna() & size.notna() & low_turn60.notna() & vol10.notna() & ind.notna()
    common = common & np.isfinite(er) & np.isfinite(ret5) & np.isfinite(size) & np.isfinite(low_turn60) & np.isfinite(vol10)
    common = common & (common.sum(axis=1) >= 100).to_frame().values

    # --- challenge: residualize ER on ret5 alone (intercept + one slope), per date, on common mask ---
    y = er.where(common)
    x = ret5.where(common)
    resid = pd.DataFrame(np.nan, index=er.index, columns=er.columns, dtype="float64")
    for dt in er.index[common.any(axis=1)]:
        m = common.loc[dt].to_numpy()
        if m.sum() < 3:
            continue
        yv = y.loc[dt].to_numpy()[m]
        xv = x.loc[dt].to_numpy()[m]
        r = _ols_resid(yv, xv)
        row = np.full(er.shape[1], np.nan)
        row[m] = r
        resid.loc[dt] = row
    resid.index.name = close.index.name
    resid.columns.name = close.columns.name
    return resid.astype("float64")

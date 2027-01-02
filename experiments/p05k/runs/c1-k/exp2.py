"""Primary factor: illiquidity / neglect premium on dynamic CSI500.

Signal = z(-log(turn_ratio)) + z(log(amihud)), cross-sectionally per date.
See notes.md for the sealed design.
"""
import numpy as np
import pandas as pd


def _zscore(x, lo=0.01, hi=0.99):
    """Cross-sectional winsorized z-score per row (date). NaN preserved."""
    x = x.astype("float64")
    valid = x.notna()
    cnt = valid.sum(axis=1)
    out = pd.DataFrame(np.nan, index=x.index, columns=x.columns, dtype="float64")
    ok = cnt >= 20
    if not ok.any():
        return out
    sub = x.loc[ok]
    # winsorize per row over valid entries only
    qlo = sub.quantile(lo, axis=1)
    qhi = sub.quantile(hi, axis=1)
    w = sub.clip(lower=qlo, upper=qhi, axis=0)
    mu = w.mean(axis=1)
    sd = w.std(axis=1, ddof=1)
    sd = sd.where(sd > 0)
    z = w.sub(mu, axis=0).div(sd, axis=0)
    out.loc[ok] = z
    return out


def compute(d):
    close = d["hfq_close"].astype("float64")
    turn = d["turn"].astype("float64")
    amount = d["amount"].astype("float64")
    in500 = d["in_csi500"].astype("float64")
    trad = d["tradable"].astype("float64")

    mask = (in500 == 1) & (trad == 1)

    # daily log-ish return via pct_change, no fill
    ret = close.pct_change(fill_method=None)
    absret = ret.abs()

    # --- turnover ratio: mean(t-19..t) / mean(t-59..t-20) ---
    t_recent = turn.rolling(20, min_periods=20).mean()
    t_prior = turn.rolling(40, min_periods=40).mean().shift(20)
    ratio = t_recent / t_prior.where(t_prior > 0)
    ratio = ratio.where(ratio > 0)
    log_ratio = np.log(ratio)

    # --- amihud: mean(|ret| / amount) over 20 sessions, scaled ---
    illiq_daily = absret / amount.where(amount > 0)
    amihud = illiq_daily.rolling(20, min_periods=10).mean() * 1e9
    amihud = amihud.where(amihud > 0)
    log_amihud = np.log(amihud)

    # restrict to active cross-section before standardizing
    lr = log_ratio.where(mask)
    la = log_amihud.where(mask)

    z_lr = _zscore(lr)
    z_la = _zscore(la)

    sig = z_la - z_lr  # high amihud + low turnover ratio => illiquid/neglected
    sig = sig.where(mask)
    sig = sig.astype("float64")
    return sig

_k_primary = compute
"""Challenge: primary illiquidity/neglect signal orthogonalized to reversal and
volatility channels (ret5, vol10), cross-sectionally per date with intercept.
Same dates, same mask, same target. See notes.md.
"""
import numpy as np
import pandas as pd


def _resid_rank(y, x1, x2):
    """Per-row OLS residual of y on [1, x1, x2] over jointly valid cells,
    then cross-sectional rank (average ties) of the residual. NaN preserved."""
    Y = y.astype("float64")
    X1 = x1.astype("float64")
    X2 = x2.astype("float64")
    valid = Y.notna() & X1.notna() & X2.notna()
    out = pd.DataFrame(np.nan, index=Y.index, columns=Y.columns, dtype="float64")
    cnt = valid.sum(axis=1)
    ok = cnt >= 20
    if not ok.any():
        return out
    Yv = Y.where(valid)
    X1v = X1.where(valid)
    X2v = X2.where(valid)
    # rank-transform controls per row to stabilize scale
    r1 = X1v.rank(axis=1, pct=True)
    r2 = X2v.rank(axis=1, pct=True)
    ry = Yv.rank(axis=1, pct=True)
    res = pd.DataFrame(np.nan, index=Y.index, columns=Y.columns, dtype="float64")
    for dt in Y.index[ok]:
        m = valid.loc[dt].values
        if m.sum() < 20:
            continue
        a = r1.loc[dt].values[m]
        b = r2.loc[dt].values[m]
        c = ry.loc[dt].values[m]
        A = np.column_stack([np.ones(m.sum()), a, b])
        # guard degenerate design
        if np.linalg.matrix_rank(A) < 3:
            continue
        coef, *_ = np.linalg.lstsq(A, c, rcond=None)
        e = c - A @ coef
        # rank the residual within the valid set
        order = np.argsort(e, kind="mergesort")
        ranks = np.empty(len(e), dtype="float64")
        ranks[order] = np.arange(1, len(e) + 1, dtype="float64")
        # average ties
        s = pd.Series(e)
        ranks = s.rank(method="average").values
        row = np.full(Y.shape[1], np.nan)
        row[m] = ranks
        res.loc[dt] = row
    return res


def challenge(d, primary):
    close = d["hfq_close"].astype("float64")
    ret = close.pct_change(fill_method=None)
    ret5 = close / close.shift(5) - 1.0
    logret = np.log(close / close.shift(1))
    vol10 = logret.rolling(10, min_periods=10).std(ddof=1)

    p = primary.astype("float64")
    # common mask: primary valid and controls valid
    valid = p.notna() & ret5.notna() & vol10.notna()
    pv = p.where(valid)
    r5 = ret5.where(valid)
    v10 = vol10.where(valid)

    out = _resid_rank(pv, r5, v10)
    out = out.where(valid)
    return out.astype("float64")

def compute(d):
    return challenge(d, _k_primary(d))

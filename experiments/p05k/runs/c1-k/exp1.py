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

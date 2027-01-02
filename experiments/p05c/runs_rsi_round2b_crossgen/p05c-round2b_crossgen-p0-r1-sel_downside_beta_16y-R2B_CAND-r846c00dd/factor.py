"""
Factor: Downside Semi-Volatility (60d), negated.  Selection set: sel_downside_beta_16y
Hypothesis: lower trailing 60-day downside semi-volatility (std of negative daily
returns) predicts HIGHER 5-day forward returns (direction = +1).

VARIANT = "raw"         -> V1: negated downside semi-deviation, masked to active universe
VARIANT = "neutralized" -> V2: V1 residualized cross-sectionally on industry dummies
                                + log(float_mv) at each date (same-date info only, causal)

Causality: rolling 60-day window ending at t inclusive; no future shifts, no
full-sample statistics. Inactive cells (in_csi500!=1 or tradable!=1) -> NaN.
"""

import numpy as np
import pandas as pd

VARIANT = "raw"  # switched to "neutralized" for V2 evaluation

WINDOW = 60
MIN_NEG_OBS = 15  # require >=15 negative-return observations in window


def _downside_semivol(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    ret = close / close.shift(1) - 1.0  # return known at date t (backward-looking)

    # strictly negative returns only; NaN returns (suspensions) stay NaN
    neg = ret.where(ret < 0)
    neg_sq = neg * neg

    # trailing WINDOW-day statistics ending at t inclusive
    neg_cnt = neg.notna().rolling(WINDOW, min_periods=1).sum()
    sum_sq = neg_sq.rolling(WINDOW, min_periods=1).sum()
    sum_val = neg.rolling(WINDOW, min_periods=1).sum()

    ok = neg_cnt >= MIN_NEG_OBS
    mean_sq = (sum_sq / neg_cnt).where(ok)
    mean_val = (sum_val / neg_cnt).where(ok)

    # sample variance of the negative-return subset: E[x^2] - E[x]^2
    var = (mean_sq - mean_val * mean_val).clip(lower=0.0)
    dsv = np.sqrt(var)

    factor = -dsv  # negate: lower downside risk -> higher value

    # mask to valid active universe at date t
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    factor = factor.where(mask)
    return factor


def _neutralize(factor: pd.DataFrame, d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Cross-sectional residualization on industry dummies + log(float_mv).

    Uses only same-date characteristics (industry_id, float_mv at t) -> causal.
    """
    out = pd.DataFrame(np.nan, index=factor.index, columns=factor.columns)
    float_mv = d["float_mv"]
    industry = d["industry_id"]
    log_mv = np.log(float_mv.where(float_mv > 0))

    for i in range(len(factor.index)):
        y = factor.iloc[i]
        mv = log_mv.iloc[i]
        ind = industry.iloc[i]
        valid = y.notna() & mv.notna() & ind.notna()
        if valid.sum() < 30:
            continue
        idx = valid[valid].index
        yv = y.loc[idx].values
        cats = pd.get_dummies(ind.loc[idx].astype(int), drop_first=True).astype(float)
        X = np.column_stack([np.ones(len(idx)), cats.values, mv.loc[idx].values])
        try:
            beta, *_ = np.linalg.lstsq(X, yv, rcond=None)
            resid = yv - X @ beta
            out.iloc[i, :] = np.nan
            out.loc[factor.index[i], idx] = resid
        except np.linalg.LinAlgError:
            continue
    return out


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    factor = _downside_semivol(d)
    if VARIANT == "neutralized":
        factor = _neutralize(factor, d)
    return factor

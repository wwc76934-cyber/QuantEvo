"""成交金额稳定性 × 短期反转 —— 动态中证500 (2009-2025)

Strictly causal: every statistic uses only data at or before date t.
Cross-sectional z-scores are computed per-date on the active universe
(in_csi500==1 & tradable==1); no full-sample statistics are used.

ROLE is a FILE-LEVEL constant (not an env var) so that each role has a
distinct code hash and the four-role matched comparison is genuine.
"""
import numpy as np
import pandas as pd

ROLE = "interaction"

WIN_STAB = 20
WIN_REV = 5


def _cs_z(df: pd.DataFrame, mask: pd.DataFrame) -> pd.DataFrame:
    """Per-date cross-sectional z-score on the active universe."""
    x = df.where(mask)
    mu = x.mean(axis=1, skipna=True)
    sd = x.std(axis=1, skipna=True, ddof=1)
    sd = sd.replace(0.0, np.nan)
    return x.sub(mu, axis=0).div(sd, axis=0).where(mask)


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"].astype("float64")
    amount = d["amount"].astype("float64")
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    mask = mask & close.notna() & amount.notna()

    # ---- Leg A: 20-day amount stability (low dispersion of log amount) ----
    la = np.log(amount.where(amount > 0))
    mu = la.rolling(WIN_STAB, min_periods=WIN_STAB).mean()
    sd = la.rolling(WIN_STAB, min_periods=WIN_STAB).std(ddof=1)
    stab = -(sd / mu.abs().clip(lower=1e-8))
    stab = stab.where(np.isfinite(stab))

    # ---- Leg B: 5-day short-term reversal (negative past return) ----
    rev = -(close / close.shift(WIN_REV) - 1.0)

    zA = _cs_z(stab, mask)
    zB = _cs_z(rev, mask)

    if ROLE == "legA":
        out = zA
    elif ROLE == "legB":
        out = zB
    elif ROLE == "add":
        out = 0.5 * zA + 0.5 * zB
    else:  # interaction
        zAB = _cs_z(zA * zB, mask)
        out = 0.5 * zA + 0.5 * zB + 0.5 * zAB

    out = out.where(mask).replace([np.inf, -np.inf], np.nan)
    return out.astype("float64")

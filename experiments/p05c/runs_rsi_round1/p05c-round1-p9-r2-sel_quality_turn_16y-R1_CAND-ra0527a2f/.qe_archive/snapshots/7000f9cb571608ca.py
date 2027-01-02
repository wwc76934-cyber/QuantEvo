import numpy as np
import pandas as pd

# V2: conditional blend  F = z(-turn60) + W * relu(z(-turn60)) * z(quality)
# Quality acts as a tie-breaker ONLY among the low-turnover half of the universe,
# leaving the high-turnover side untouched (pure low_turn60 there).

W_QUALITY = 0.5
QUALITY_COLS = ["roe", "gross_margin", "cfo_per_share"]


def _xz(df: pd.DataFrame) -> pd.DataFrame:
    """Per-date cross-sectional rank z-score (causal: uses only same-date cross-section)."""
    r = df.rank(axis=1, pct=True)
    mu = r.mean(axis=1)
    sd = r.std(axis=1).replace(0.0, np.nan)
    return r.sub(mu, axis=0).div(sd, axis=0)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    uni = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # --- Leg 1: low turnover (60d mean of daily turnover rate, negated) ---
    turn = d["turn"].where(uni)
    lowturn = -turn.rolling(60, min_periods=40).mean()
    z_lt = _xz(lowturn)

    # --- Leg 2: PIT quarterly quality index (pub_date-aligned, so value at t is known at t) ---
    qz = []
    for c in QUALITY_COLS:
        v = d[c].where(uni)
        qz.append(_xz(v))
    acc = None
    cnt = None
    for z in qz:
        a = z.fillna(0.0)
        c = z.notna().astype(float)
        acc = a if acc is None else acc + a
        cnt = c if cnt is None else cnt + c
    z_quality = acc.div(cnt.replace(0.0, np.nan))  # mean of available quality z-scores
    # neutral where no fundamentals published yet (pre-2014)
    z_quality = z_quality.where(cnt > 0, 0.0)

    # conditional tilt: only where low-turn signal is positive (low-turnover half)
    tilt = z_lt.clip(lower=0.0)
    F = z_lt + W_QUALITY * tilt * z_quality
    return F.where(uni & F.notna())

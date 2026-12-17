"""V1 blend: 0.7*z(low_turn60) + 0.3*z(PIT quality: roe, gross_margin, cfo_per_share).
Strictly causal: per-date cross-sectional z only; PIT fundamentals used as-is (pub_date-aligned);
freshness guard NaNs fundamentals unchanged >260 trading days; universe-masked.
"""
import numpy as np
import pandas as pd

WINDOW = 60
W_TURN = 0.7
W_QUAL = 0.3
STALE_DAYS = 260


def _z_cs(df: pd.DataFrame) -> pd.DataFrame:
    """Per-date cross-sectional z-score (uses only same-date info -> causal)."""
    mu = df.mean(axis=1)
    sd = df.std(axis=1, ddof=1)
    z = df.sub(mu, axis=0).div(sd.replace(0.0, np.nan), axis=0)
    return z.clip(-3, 3)


def _fresh(df: pd.DataFrame) -> pd.DataFrame:
    """True where values changed within the last STALE_DAYS trading days (causal)."""
    changed = ~df.eq(df.shift(1))
    changed.iloc[0] = True
    pos = np.arange(len(df))[:, None]
    chg_pos = pd.DataFrame(np.where(changed.values, pos, np.nan),
                           index=df.index, columns=df.columns).ffill()
    age = pos - chg_pos.values
    return pd.DataFrame(age <= STALE_DAYS, index=df.index, columns=df.columns)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    valid = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # --- low-turnover leg ---
    turn_m = d["turn"].where(valid)
    turn60 = turn_m.rolling(WINDOW, min_periods=int(WINDOW * 0.8)).mean()
    low_turn = _z_cs(-turn60)

    # --- PIT quality leg: mean of per-field cross-sectional z ---
    parts = []
    for name in ("roe", "gross_margin", "cfo_per_share"):
        f = d[name].where(valid)
        f = f.where(_fresh(f))
        parts.append(_z_cs(f))
    qual = (parts[0] + parts[1] + parts[2]) / 3.0

    score = W_TURN * low_turn + W_QUAL * qual
    return score.where(valid)

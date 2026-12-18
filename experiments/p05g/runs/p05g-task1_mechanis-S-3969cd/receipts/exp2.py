import numpy as np
import pandas as pd


def _cs_z(df):
    """Cross-sectional z-score, row-wise, robust to NaN."""
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def _mask(d):
    m = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return m


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    turn = d["turn"]
    mask = _mask(d)

    # --- Low turnover: average daily turnover over trailing 60d (causal) ---
    turn60 = turn.rolling(60, min_periods=40).mean()
    low_turn = -turn60  # high value = low turnover

    # --- Momentum: 12-1 (skip most recent 20d) ---
    mom = close.shift(20) / close.shift(240) - 1.0

    z_turn = _cs_z(low_turn.where(mask))
    z_mom = _cs_z(mom.where(mask))

    # Simple additive combination (equal weight)
    combo = 0.5 * z_turn + 0.5 * z_mom
    return combo.where(mask)

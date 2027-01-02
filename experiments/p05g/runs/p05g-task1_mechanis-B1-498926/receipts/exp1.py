"""Low-turnover x momentum research factor (CSI500, strictly causal).

V1: standalone low-turnover leg (sign-flipped average daily turnover, 60d).
"""
import numpy as np
import pandas as pd


def _cs_z(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional z-score per date (row-wise), robust to NaN."""
    mu = df.mean(axis=1)
    sd = df.std(axis=1).replace(0, np.nan)
    return df.sub(mu, axis=0).div(sd, axis=0)


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    turn = d["turn"]
    in500 = d["in_csi500"]
    trad = d["tradable"]

    active = (in500 == 1) & (trad == 1)

    # --- low turnover: mean daily turnover over trailing 60 trading days (inclusive of t) ---
    turn60 = turn.rolling(60, min_periods=40).mean()
    low_turn = -turn60  # high score = low turnover

    score = _cs_z(low_turn)
    score = score.where(active)
    return score

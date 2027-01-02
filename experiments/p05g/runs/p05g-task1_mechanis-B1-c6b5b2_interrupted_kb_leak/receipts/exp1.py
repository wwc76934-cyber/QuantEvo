"""E1: standalone low-turnover factor (pre-registered H1).

score = -mean(turn, 60d), cross-sectionally rank-normalized within the active
CSI500 universe. Strictly causal: only trailing windows, no future shifts.
"""
import numpy as np
import pandas as pd


def _rank_z(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional rank -> z-score, per date, NaN-safe."""
    r = df.rank(axis=1, pct=True)
    mu = r.mean(axis=1)
    sd = r.std(axis=1).replace(0, np.nan)
    return r.sub(mu, axis=0).div(sd, axis=0)


def compute(d: dict) -> pd.DataFrame:
    turn = d["turn"].astype(float)
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # trailing 60-day average turnover, min 40 valid observations
    t60 = turn.rolling(60, min_periods=40).mean()

    score = -t60
    score = score.where(active)
    out = _rank_z(score)
    return out.where(active)

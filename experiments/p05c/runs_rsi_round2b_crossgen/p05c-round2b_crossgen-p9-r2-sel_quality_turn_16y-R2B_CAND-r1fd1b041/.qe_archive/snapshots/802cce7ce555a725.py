"""V0 baseline: standalone low_turn60 (direction +1). Causal, per-date cross-sectional z only."""
import numpy as np
import pandas as pd

WINDOW = 60


def _z_cs(df: pd.DataFrame) -> pd.DataFrame:
    """Per-date cross-sectional z-score (uses only same-date info -> causal)."""
    mu = df.mean(axis=1)
    sd = df.std(axis=1, ddof=1)
    z = df.sub(mu, axis=0).div(sd.replace(0.0, np.nan), axis=0)
    return z.clip(-3, 3)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    turn = d["turn"]
    valid = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    turn_m = turn.where(valid)

    turn60 = turn_m.rolling(WINDOW, min_periods=int(WINDOW * 0.8)).mean()
    score = _z_cs(-turn60)
    return score.where(valid)

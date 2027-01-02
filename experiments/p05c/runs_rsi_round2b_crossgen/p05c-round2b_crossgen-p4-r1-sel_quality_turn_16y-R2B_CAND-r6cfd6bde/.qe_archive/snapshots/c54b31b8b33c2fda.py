import numpy as np
import pandas as pd


def _xrank(df: pd.DataFrame) -> pd.DataFrame:
    """Per-date cross-sectional percentile rank in [0,1] (causal: uses only same-date info)."""
    return df.rank(axis=1, pct=True)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Composite: 0.7*rank(-turn60) + 0.3*rank(quality_pit).

    quality_pit = equal-weight mean of per-date cross-sectional percentile ranks of
    PIT quarterly {roe, gross_margin, cfo_per_share}, each forward-filled max 90
    trading days (quarterly staleness guard), masked to the active universe.
    Direction +1: low turnover + high quality -> high score.
    """
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # --- low turnover leg ---
    t60 = d["turn"].rolling(60, min_periods=30).mean()
    low_turn = _xrank(-t60)

    # --- PIT quality leg ---
    q_parts = []
    for col in ["roe", "gross_margin", "cfo_per_share"]:
        x = d[col].ffill(limit=90)
        q_parts.append(_xrank(x.where(univ)))
    quality = sum(q_parts) / len(q_parts)

    f = 0.7 * low_turn + 0.3 * quality
    return f.where(univ)

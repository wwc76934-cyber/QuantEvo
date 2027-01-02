import numpy as np
import pandas as pd


def _xrank(df: pd.DataFrame) -> pd.DataFrame:
    """Per-date cross-sectional percentile rank in [0,1] (causal: same-date info only)."""
    return df.rank(axis=1, pct=True)


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Multiplicative quality-conditioned low turnover (direction +1).

    F = rank(-turn60) * (0.7 + 0.6 * quality_rank)
    Quality acts as a tie-breaker/tilt WITHIN low-turnover names rather than an
    additive blend, so the Top-50 stays low-turnover but reorders toward quality.
    """
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    t60 = d["turn"].rolling(60, min_periods=30).mean()
    low_turn = _xrank(-t60)

    q_parts = []
    for col in ["roe", "gross_margin", "cfo_per_share"]:
        x = d[col].ffill(limit=90)
        q_parts.append(_xrank(x.where(univ)))
    quality = sum(q_parts) / len(q_parts)

    f = low_turn * (0.7 + 0.6 * quality)
    return f.where(univ)

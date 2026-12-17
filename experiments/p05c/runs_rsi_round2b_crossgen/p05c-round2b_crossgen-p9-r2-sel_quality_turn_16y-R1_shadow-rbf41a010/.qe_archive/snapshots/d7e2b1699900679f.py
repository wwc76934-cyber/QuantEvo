import numpy as np
import pandas as pd

# VARIANT: "combo50" = 0.5*low_turn60 + 0.5*quality; "combo75" = 0.75*low_turn60 + 0.25*quality
VARIANT = "combo75"


def _zrank(x: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional percentile rank per date (uses only same-date info: causal)."""
    return x.rank(axis=1, pct=True)


def _quality(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """PIT fundamental quality composite: mean of per-date cross-sectional ranks of
    roe, gross_margin, cfo_per_share. Fundamentals are pub_date-aligned (PIT) in panel.
    NaN-safe: average of available legs; NaN only if all legs missing (pre-2014)."""
    legs = [_zrank(d[col]) for col in ("roe", "gross_margin", "cfo_per_share")]
    s = legs[0].fillna(0.0) + legs[1].fillna(0.0) + legs[2].fillna(0.0)
    cnt = legs[0].notna().astype(float) + legs[1].notna().astype(float) + legs[2].notna().astype(float)
    q = s / cnt.where(cnt > 0.0)  # NaN if all three legs missing (pre-2014)
    return q


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    turn = d["turn"]
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # low_turn60: negative of backward-looking 60d mean turnover (direction +1)
    turn60 = turn.rolling(60, min_periods=40).mean()
    low_turn60 = -turn60

    if VARIANT == "lowturn":
        f = _zrank(low_turn60)
    elif VARIANT == "quality":
        f = _quality(d)
    elif VARIANT == "combo75":
        q = _quality(d)
        f = 0.75 * _zrank(low_turn60) + 0.25 * _zrank(q)
    else:  # combo50
        q = _quality(d)
        f = 0.5 * _zrank(low_turn60) + 0.5 * _zrank(q)

    return f.where(univ)

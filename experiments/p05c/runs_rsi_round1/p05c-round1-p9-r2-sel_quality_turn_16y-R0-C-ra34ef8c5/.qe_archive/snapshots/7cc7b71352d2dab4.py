import pandas as pd
import numpy as np


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """PIT quality composite: mean per-date cross-sectional rank of roe, gross_margin, cfo_per_share.

    Fundamentals are pub_date-aligned (PIT). Quality available 2014+; NaN elsewhere.
    """
    valid = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    def xr(s: pd.DataFrame) -> pd.DataFrame:
        return s.where(valid).rank(axis=1, pct=True)

    parts = [xr(d["roe"]), xr(d["gross_margin"]), xr(d["cfo_per_share"])]
    q = sum(parts) / 3.0
    # require at least 2 of 3 legs present on a given date
    n = sum(p.notna().astype(int) for p in parts)
    q = q.where(n >= 2)
    return q.where(valid)

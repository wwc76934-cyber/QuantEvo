import pandas as pd
import numpy as np


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """50/50 blend: rank(-turn60) + rank(PIT quality composite). NaN where either leg missing."""
    valid = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    t = d["turn"].where(valid)
    lt = -(t.rolling(60, min_periods=20).mean())
    lt_r = lt.rank(axis=1, pct=True)

    def xr(s: pd.DataFrame) -> pd.DataFrame:
        return s.where(valid).rank(axis=1, pct=True)

    parts = [xr(d["roe"]), xr(d["gross_margin"]), xr(d["cfo_per_share"])]
    q = sum(parts) / 3.0
    n = sum(p.notna().astype(int) for p in parts)
    q = q.where(n >= 2)
    q_r = q.rank(axis=1, pct=True)

    f = 0.5 * lt_r + 0.5 * q_r
    return f.where(valid & lt_r.notna() & q_r.notna())

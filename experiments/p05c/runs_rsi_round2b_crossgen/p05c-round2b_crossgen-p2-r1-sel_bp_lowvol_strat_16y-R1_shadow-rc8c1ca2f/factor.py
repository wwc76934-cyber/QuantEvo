"""Minimal causal factor: book-to-price rank (value leg, direction +1)."""
import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    pb = d["pb_mrq"]
    bp = 1.0 / pb.where(pb > 0)
    f = bp.rank(axis=1, pct=True)
    ok = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    return f.where(ok)

"""Standalone value leg: rank of Book-to-Price 1/pb_mrq (direction +1). Causal, masked to CSI500 active universe."""
import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    pb = d["pb_mrq"]
    in_uni = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    bp = 1.0 / pb.replace([np.inf, -np.inf], np.nan)
    return bp.rank(axis=1, pct=True).where(in_uni)

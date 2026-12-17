import numpy as np
import pandas as pd


def compute(d):
    """Standalone Value leg: book-to-price 1/pb_mrq, cross-sectionally ranked.

    Direction +1: high BP (cheap) scores high. Causal, masked to CSI500-tradable.
    """
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    pb = d["pb_mrq"]
    bp = (1.0 / pb.where(pb > 0)).where(mask)
    return bp.rank(axis=1, pct=True).where(mask)

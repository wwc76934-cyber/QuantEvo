import numpy as np
import pandas as pd

def compute(d):
    pb = d["pb_mrq"]
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1) & (pb > 0) & pb.notna()
    bp = pb.where(mask)
    f = bp.rank(axis=1, pct=True)
    return f.where(mask)

import numpy as np
import pandas as pd

def compute(d):
    pb = d["pb_mrq"]
    univ = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    bp = pd.DataFrame(np.where(pb > 0, 1.0 / pb, np.nan), index=pb.index, columns=pb.columns)
    r = bp.rank(axis=1, pct=True) - 0.5
    return r.where(univ)

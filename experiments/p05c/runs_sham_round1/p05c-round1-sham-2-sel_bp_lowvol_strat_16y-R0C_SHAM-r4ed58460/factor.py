import pandas as pd
import numpy as np

NAME = "bp_lowvol60_combo"

def compute(d):
    pb = d["pb_mrq"]
    close = d["hfq_close"]
    ret = np.log(close / close.shift(1))
    vol60 = ret.rolling(60, min_periods=40).std()
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    bp = 1.0 / pb.where(pb > 0)
    r_bp = bp.rank(axis=1, pct=True)
    r_lv = (-vol60).rank(axis=1, pct=True)
    f = 0.5 * r_bp + 0.5 * r_lv            # equal-weight rank blend
    f = f.where(mask & r_bp.notna() & r_lv.notna())
    return f

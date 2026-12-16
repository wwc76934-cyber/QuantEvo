"""CSI500 low-turnover composite (direction +1): equal-weight rank blend of
A) turnover stability  = -mean(turn, 60d)
B) value               = NaN-aware mean of EP (1/pe_ttm>0) and BP (1/pb_mrq>0) ranks
C) quality             = trailing ROE (PIT, past-only ffill; NaN before 2014)
Composite is NaN-aware: mean of available component percentile ranks per date.
Strictly causal: trailing windows only, per-date cross-sectional ranks, past-only ffill.
"""
import numpy as np
import pandas as pd


def compute(d):
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    def rk(sig):
        return sig.where(mask).rank(axis=1, pct=True)

    # A: turnover stability
    r_a = rk(-d["turn"].rolling(60, min_periods=40).mean())

    # B: value (EP + BP)
    pe, pb = d["pe_ttm"], d["pb_mrq"]
    ep = pd.DataFrame(np.where(pe > 0, 1.0 / pe, np.nan), index=pe.index, columns=pe.columns)
    bp = pd.DataFrame(np.where(pb > 0, 1.0 / pb, np.nan), index=pb.index, columns=pb.columns)
    r_ep, r_bp = rk(ep), rk(bp)
    cnt_b = r_ep.notna().astype(float) + r_bp.notna().astype(float)
    r_b = (r_ep.fillna(0.0) + r_bp.fillna(0.0)) / cnt_b.where(cnt_b > 0)

    # C: quality (ROE, past-only forward fill)
    r_c = rk(d["roe"].ffill(limit=252))

    # NaN-aware equal-weight blend of available components
    cnt = r_a.notna().astype(float) + r_b.notna().astype(float) + r_c.notna().astype(float)
    sig = (r_a.fillna(0.0) + r_b.fillna(0.0) + r_c.fillna(0.0)) / cnt.where(cnt > 0)
    return sig.where(mask)

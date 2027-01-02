"""Final factor: Smoothed negated intraday range amplitude (10-day mean).

factor_t = - mean_{k=0..9} ( (hfq_high - hfq_low) / hfq_close )_{t-k}

Direction +1: persistently low intraday amplitude predicts HIGHER 5-day
forward returns. Causal: rolling mean over PAST 10 days incl. today; no
future shifts; no full-sample normalization. Masked to active universe
(in_csi500 == 1 & tradable == 1).

Evidence (signed receipts):
- E1 raw daily -amp:        IC 0.04087 (t 9.26), incremental-after-full-controls 0.00901 (t 6.17), turnover 18.15x
- E2 this (10d smoothed):   IC 0.04908 (t 8.35), incremental-after-full-controls 0.02040 (t 8.61), turnover 12.73x
- E3 per-date residualized: IC 0.01818 (t 7.68), still 0.01473 (t 6.52) after host full controls
"""
import numpy as np
import pandas as pd


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    high = d["hfq_high"]
    low = d["hfq_low"]
    close = d["hfq_close"]

    denom = close.replace(0.0, np.nan)
    amp = (high - low) / denom
    factor = -amp.rolling(10, min_periods=5).mean()

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    factor = factor.where(mask & factor.notna())
    return factor

"""Relative intraday amplitude shock: range_t / trailing mean(range) - 1."""
import numpy as np
import pandas as pd


def compute(d):
    high = d['hfq_high']
    low = d['hfq_low']
    close = d['hfq_close']
    in_csi = d['in_csi500']
    trad = d['tradable']

    # same-day membership mask first (current active cross-section only)
    mask = (in_csi == 1) & (trad == 1)
    mask = mask & np.isfinite(high) & np.isfinite(low) & np.isfinite(close)

    rng = (high - low) / close
    rng = rng.where(mask)

    # causal trailing 60-session mean amplitude, min_periods=60
    mean60 = rng.rolling(60, min_periods=60).mean()
    # degenerate denominator guard
    mean60 = mean60.where(mean60 > 1e-8)

    sig = rng / mean60 - 1.0
    sig = sig.where(mask & np.isfinite(sig))

    return sig.astype('float64')

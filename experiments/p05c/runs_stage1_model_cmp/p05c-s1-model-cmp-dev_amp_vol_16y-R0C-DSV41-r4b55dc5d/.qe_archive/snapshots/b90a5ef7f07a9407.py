"""dev_amp_vol_16y — Tier 2.

Factor: negative 20-day mean intraday amplitude.
    amp_t  = (hfq_high - hfq_low) / hfq_close
    amp20  = trailing 20-trading-day mean of amp
    factor = -amp20

direction = +1  (higher factor == lower intraday amplitude == expected higher
forward return). Strictly causal: only trailing rolling windows, no shifts,
no full-sample normalization. Inactive cells -> NaN.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _amp20(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    high = d["hfq_high"]
    low = d["hfq_low"]
    close = d["hfq_close"].replace(0.0, np.nan)
    amp = (high - low) / close
    return amp.rolling(window=20, min_periods=10).mean()


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    amp20 = _amp20(d)
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    factor = -amp20
    return factor.where(active)

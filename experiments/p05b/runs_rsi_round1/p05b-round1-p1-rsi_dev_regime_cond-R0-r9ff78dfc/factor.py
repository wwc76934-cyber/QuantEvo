"""H4: date-gating — RSI-dev reversal signal ONLY in causal HIGH-vol regimes, NaN otherwise.

The last distinct way a market-level regime can act: gate entire dates. Strictly causal
regime as before (mkt_vol vs median of previous 252 sessions only). Coverage drops to
roughly the high-vol days; comparability caveat noted in notes.md.
"""
from __future__ import annotations

import pandas as pd

RSI_WINDOW = 25
VOL_WINDOW = 10
REGIME_WINDOW = 252


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    active = active & close.notna()

    ret1 = close / close.shift(1) - 1.0
    up = ret1.clip(lower=0.0)
    dn = (-ret1).clip(lower=0.0)
    avg_up = up.rolling(RSI_WINDOW, min_periods=RSI_WINDOW).mean()
    avg_dn = dn.rolling(RSI_WINDOW, min_periods=RSI_WINDOW).mean()
    rsi_dev = 100.0 * avg_up / (avg_up + avg_dn) - 50.0

    vol10 = ret1.rolling(VOL_WINDOW, min_periods=VOL_WINDOW).std()
    mkt_vol = vol10.where(active).median(axis=1)
    roll_med = mkt_vol.shift(1).rolling(REGIME_WINDOW, min_periods=126).median()
    high_vol = (mkt_vol > roll_med) & roll_med.notna()

    sig = -(rsi_dev.rank(axis=1, pct=True) - 0.5)
    sig = sig.where(high_vol)  # gate: keep only HIGH-vol dates

    return sig.where(active)

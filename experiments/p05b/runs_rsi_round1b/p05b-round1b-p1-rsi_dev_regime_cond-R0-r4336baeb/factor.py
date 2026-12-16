"""RSI-deviation reversal factor (unconditional baseline) — strictly causal.

factor = 50 - WilderRSI(hfq_close, 14)
Direction +1: oversold (low RSI) -> high factor -> expected 5-day rebound.

Causality: only trailing operations (diff, ewm with min_periods); no shifts of the
form shift(-k), no full-sample normalization/medians/quantiles, no cross-date lookahead.
Inactive cells (in_csi500 != 1 or tradable != 1) are returned as NaN.

Selected as final after exp-001..005: best mean RankIC (0.03951) and best incremental
residual IC (0.01287, t=3.58); regime sign-flip and horizon-switch conditioning did not
beat it on IC (see notes.md).
"""
import numpy as np
import pandas as pd

RSI_WIN = 14


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    active = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    delta = close.diff()
    up = delta.clip(lower=0.0)
    dn = -delta.clip(upper=0.0)
    # Wilder smoothing = EWM with alpha=1/n, trailing only (causal).
    au = up.ewm(alpha=1.0 / RSI_WIN, min_periods=RSI_WIN, adjust=False).mean()
    ad = dn.ewm(alpha=1.0 / RSI_WIN, min_periods=RSI_WIN, adjust=False).mean()
    denom = au + ad
    rsi = 100.0 * au / denom.where(denom > 0.0)

    factor = 50.0 - rsi
    return factor.where(active)

# -*- coding: utf-8 -*-
"""FINAL — V5: Turnover-aware low-volatility + low-turnover blend (direction +1).

Rescue study outcome for short-horizon reversal/liquidity signals (CSI500 2009-2025):
the fast reversal/liquidity-instability legs were removed after receipts showed they add
churn (19.86x implied turnover) without adding blend IC or incremental value. What survives
is the maximally persistent core, heavily smoothed to minimise biweekly turnover:

  factor = 0.5 * rank(-vol10) + 0.5 * rank(-turn60), smoothed over 10 days

Receipt exp-005-09a06c38: RankIC 0.0445 (NW t=7.29, p<1e-4), all sub-periods positive
(0.0397 / 0.0438 / 0.0538), implied biweekly TopK turnover 7.50x.
Backtest bt-003 (TS-CSNet V2, 2017-2025, biweekly Top50): 0x +2.05%, 1x +0.18%,
2x -1.65%, actual turnover 6.43x — best net result of all variants tested.

Causality: trailing windows only; per-date cross-sectional ranks; no shift(-k);
no full-sample normalization; inactive cells (not in CSI500 or not tradable) are NaN.
"""
import numpy as np
import pandas as pd


def _rankz(df: pd.DataFrame) -> pd.DataFrame:
    """Per-date cross-sectional centered rank in [-0.5, 0.5]."""
    return df.rank(axis=1, pct=True) - 0.5


def compute(d: dict) -> pd.DataFrame:
    close = d["hfq_close"]
    turn = d["turn"]

    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)
    mask = mask.fillna(False).astype(bool)

    # daily returns (past-only)
    ret1 = close.pct_change()

    # low-volatility leg: negate trailing 10-day return volatility
    vol10 = ret1.rolling(10, min_periods=6).std()
    lowvol = _rankz(-vol10)

    # low-turnover leg: negate trailing 60-day mean turnover rate
    turn60 = turn.rolling(60, min_periods=20).mean()
    lowturn = _rankz(-turn60)

    # equal-weight persistent legs, then smooth composite over 10 trading days
    factor = 0.5 * lowvol + 0.5 * lowturn
    factor = factor.rolling(10, min_periods=6).mean()

    return factor.where(mask)

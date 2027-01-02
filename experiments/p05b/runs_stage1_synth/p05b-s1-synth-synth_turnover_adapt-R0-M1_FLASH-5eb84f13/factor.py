"""FINAL (v5): extreme-compressed fresh 3-day reversal + slow low-turnover anchor, 50/50.
Direction +1 (higher score => higher predicted 5d forward return).

Mechanisms, each independently validated by signed receipts (see notes.md):
  1. fast = -ret3: fresh short-term reversal alpha (exp-001: resid-full-ctrl t=4.25),
     but raw form decays between biweekly rebalances (bw rank autocorr 0.0025)
     => 16.8x turnover, fees flip +1.41% gross to -3.33% net (turnover trap).
  2. clip(rank(fast), 0.15, 0.85): caps transient crasher/soarer extremes that
     enter the Top-20 then exit next rebalance (exp-005: best net at all fee levels).
  3. slow = -mean(turn, 60): low-turnover premium + 60d rank memory anchors
     cross-sectional ordering across rebalances (exp-003/004: turnover 16.8->6.6-11.4x).

Strictly causal: shift(3)/rolling windows reference past data only; no future shifts,
no full-sample normalization; masked to in_csi500==1 & tradable==1, NaN elsewhere.
Final receipt exp-005-73c0e2a8: RankIC 0.05663, NW t=3.4947, p=0.00047, days=194;
implied biweekly turnover 10.52x (v1: 16.78x); backtest 1x-fee Ann_Excess +7.34% (IR 2.07).
"""
import pandas as pd
import numpy as np


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    turn = d["turn"]
    mask = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    fast = -(close / close.shift(3) - 1.0)           # fresh 3-day reversal (past-only)
    slow = -turn.rolling(60, min_periods=20).mean()  # slow low-turnover anchor (past-only)

    fast_r = fast.rank(axis=1, pct=True).clip(lower=0.15, upper=0.85)
    slow_r = slow.rank(axis=1, pct=True)
    f = 0.5 * fast_r + 0.5 * slow_r
    return f.where(mask)

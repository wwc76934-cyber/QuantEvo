"""v1 Liquidity-Calm Smoothed Reversal (direction=1).

Hypothesis: short-horizon reversal expressed LONG stability — skip-1 5d losers that
show LOW turnover spikes, LOW liquidity CV, and LOW 60d turnover — smoothed with EWMA
to control biweekly turnover. Strictly causal: rolling past windows + per-date
cross-sectional ranks only; masked to in_csi500 & tradable.
"""
import numpy as np
import pandas as pd


def _z(x: pd.DataFrame) -> pd.DataFrame:
    """Per-date cross-sectional rank centered at 0 (causal: same-date info only)."""
    return x.rank(axis=1, pct=True) - 0.5


def _ind_demean(f: pd.DataFrame, ind: pd.DataFrame) -> pd.DataFrame:
    """Demean f within same-date industry groups (causal cross-sectional op)."""
    s = f.stack()
    ind_s = ind.stack().reindex(s.index)
    return (s - s.groupby(ind_s).transform("mean")).unstack()


def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    close = d["hfq_close"]
    turn = d["turn"]
    amount = d["amount"]
    uni = (d["in_csi500"] == 1) & (d["tradable"] == 1)

    # --- fast leg: skip-1 5-day reversal (close[t-1] vs close[t-6], no future) ---
    rev5 = -(close.shift(1) / close.shift(6) - 1.0)

    # --- liquidity calm: low recent turnover spike vs 60d base ---
    turn5 = turn.rolling(5, min_periods=3).mean()
    turn60 = turn.rolling(60, min_periods=30).mean()
    calm_spike = -(turn5 / turn60.replace(0.0, np.nan))

    # --- liquidity stability: low CV of log amount over 20d ---
    la = np.log(amount.clip(lower=1e-9) + 1.0)
    la_m = la.rolling(20, min_periods=10).mean()
    la_s = la.rolling(20, min_periods=10).std()
    stab = -(la_s / la_m.replace(0.0, np.nan))

    # --- slow anchor: low 60d turnover, further smoothed 20d (turnover control) ---
    low_turn = -turn.rolling(60, min_periods=30).mean()
    low_turn_s = low_turn.ewm(span=20, min_periods=10).mean()

    f = 1.00 * _z(rev5) + 0.75 * _z(calm_spike) + 0.75 * _z(stab) + 1.00 * _z(low_turn_s)

    # EWMA smoothing for turnover control (past-only weights)
    f = f.ewm(span=10, min_periods=5).mean()

    # industry demean (same-date cross-section) + valid-universe mask
    f = _ind_demean(f, d["industry_id"])
    f = f.where(uni)
    return f

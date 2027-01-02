"""CSI500 low-turnover / low-volatility composite factor (v2, turnover-aware).

Pre-registered hypothesis (see notes.md):
  LOW_TURN60  = 60-day average daily turnover rate, LOW is good  -> negative sign
  LOW_VOL20   = 20-day realized volatility of daily returns, LOW is good -> negative sign

v2 refinement (pre-registered in notes.md after exp1/exp2, before exp3/exp4):
  The signal is strong (exp1: mean Rank-IC +0.0521, NW t 8.43, full-control
  residual IC +0.0167, t 8.78) but the long-only Top-50 implementation failed at
  1x fees (exp2: -1.03% excess, 7.92x one-way turnover).  The binding failure is
  implementation churn, not signal.  v2 therefore:
    1. keeps the same two low-direction legs and the same negative sign;
    2. smooths the daily score over a short trailing window (5-day mean) to cut
       rebalance churn;
    3. applies a conjunction tilt: names that are in the low half of BOTH legs
       get a bonus, names in the high half of either leg get a penalty, so the
       portfolio concentrates on stocks that are simultaneously quiet and low-vol.

Strictly causal: every statistic uses trailing windows only (rolling / ewm),
no shift(-k), no full-sample normalization, and the universe is masked to
in_csi500 == 1 & tradable == 1.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _mask(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Valid active universe mask (dates x securities)."""
    in_csi = d.get("in_csi500")
    tradable = d.get("tradable")
    mask = pd.DataFrame(True, index=d["hfq_close"].index, columns=d["hfq_close"].columns)
    if in_csi is not None:
        mask &= in_csi.fillna(0).astype(float) == 1.0
    if tradable is not None:
        mask &= tradable.fillna(0).astype(float) == 1.0
    return mask


def _zscore_cs(x: pd.DataFrame, mask: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional z-score per date, computed only on the active universe."""
    xm = x.where(mask)
    mu = xm.mean(axis=1, skipna=True)
    sd = xm.std(axis=1, skipna=True, ddof=1)
    z = xm.sub(mu, axis=0).div(sd.replace(0.0, np.nan), axis=0)
    return z.where(mask)


def _winsor_cs(x: pd.DataFrame, mask: pd.DataFrame, q: float = 0.01) -> pd.DataFrame:
    """Cross-sectional winsorization at [q, 1-q] per date (same-date only)."""
    xm = x.where(mask)
    lo = xm.quantile(q, axis=1)
    hi = xm.quantile(1.0 - q, axis=1)
    return xm.clip(lower=lo, upper=hi, axis=0).where(mask)


def _rank_pct_cs(x: pd.DataFrame, mask: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional percentile rank in [0, 1] per date (same-date only)."""
    xm = x.where(mask)
    return xm.rank(axis=1, pct=True, na_option="keep").where(mask)


# ---------------------------------------------------------------------------
# factor
# ---------------------------------------------------------------------------

def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Return dates x securities factor score (higher = more attractive).

    Higher score = lower 60d average turnover AND lower 20d return volatility,
    with a conjunction tilt toward names that are low on both legs.
    """
    close = d["hfq_close"].astype(float)
    turn = d["turn"].astype(float)
    mask = _mask(d)

    # --- leg 1: 60-day average daily turnover (low is good) -----------------
    turn60 = turn.rolling(60, min_periods=40).mean().where(mask)

    # --- leg 2: 20-day realized volatility of daily returns (low is good) ---
    ret = close.pct_change(fill_method=None)
    ret = ret.where(ret.abs() < 0.5)          # guard against data errors
    vol20 = ret.rolling(20, min_periods=15).std(ddof=1).where(mask)

    # --- cross-sectional standardization (same-date only) -------------------
    z_turn = _zscore_cs(_winsor_cs(turn60, mask), mask)
    z_vol = _zscore_cs(_winsor_cs(vol20, mask), mask)

    # --- conjunction tilt: low on BOTH legs is the cleanest expression ------
    # percentile ranks in [0,1]; low rank = low turnover / low vol = good
    r_turn = _rank_pct_cs(turn60, mask)
    r_vol = _rank_pct_cs(vol20, mask)
    both_low = ((r_turn < 0.5) & (r_vol < 0.5)).astype(float)
    either_high = ((r_turn > 0.5) | (r_vol > 0.5)).astype(float)
    tilt = both_low - either_high            # +1 both low, -1 otherwise, 0 mixed

    # --- composite: low is good -> negate both legs -------------------------
    raw = -0.5 * (z_turn + z_vol) + 0.25 * tilt
    raw = raw.where(z_turn.notna() & z_vol.notna()).where(mask)

    # --- turnover-aware smoothing: 5-day trailing mean of the daily score ---
    score = raw.rolling(5, min_periods=3).mean()
    score = score.where(mask)

    return score

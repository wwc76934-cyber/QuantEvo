"""CSI500 low-turnover / low-volatility composite factor.

Pre-registered hypothesis (see notes.md):
  LOW_TURN60  = 60-day average daily turnover rate, LOW is good  -> negative sign
  LOW_VOL20   = 20-day realized volatility of daily returns, LOW is good -> negative sign

Composite = equal-weight average of the two cross-sectionally standardized,
low-direction legs.  Direction is encoded in the code (negative sign), so the
harness is called with direction = +1.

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
    """Cross-sectional winsorization at [q, 1-q] per date (trailing-free, same-date only)."""
    xm = x.where(mask)
    lo = xm.quantile(q, axis=1)
    hi = xm.quantile(1.0 - q, axis=1)
    return xm.clip(lower=lo, upper=hi, axis=0).where(mask)


# ---------------------------------------------------------------------------
# factor
# ---------------------------------------------------------------------------

def compute(d: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Return dates x securities factor score (higher = more attractive).

    Higher score = lower 60d average turnover AND lower 20d return volatility.
    """
    close = d["hfq_close"].astype(float)
    turn = d["turn"].astype(float)
    mask = _mask(d)

    # --- leg 1: 60-day average daily turnover (low is good) -----------------
    # trailing mean over the last 60 observations, min 40 valid days
    turn60 = turn.rolling(60, min_periods=40).mean()
    # require the stock to be active today
    turn60 = turn60.where(mask)

    # --- leg 2: 20-day realized volatility of daily returns (low is good) ---
    ret = close.pct_change(fill_method=None)
    # guard against extreme data errors in the return series
    ret = ret.where(ret.abs() < 0.5)
    vol20 = ret.rolling(20, min_periods=15).std(ddof=1)
    vol20 = vol20.where(mask)

    # --- cross-sectional standardization (same-date only) -------------------
    z_turn = _zscore_cs(_winsor_cs(turn60, mask), mask)
    z_vol = _zscore_cs(_winsor_cs(vol20, mask), mask)

    # --- composite: low is good -> negate both legs -------------------------
    # equal-weight; require both legs to be present so the score is clean
    score = -0.5 * (z_turn + z_vol)
    score = score.where(z_turn.notna() & z_vol.notna())
    score = score.where(mask)

    return score
